"""
SIP Protocol Core Module
"""
import asyncio
import socket
import re
import uuid
import time
from typing import Dict, List, Optional, Tuple, Callable
from dataclasses import dataclass
from enum import Enum
import structlog

from backend.config.settings import settings

logger = structlog.get_logger()


class SipMethod(str, Enum):
    """SIP method enumeration"""
    INVITE = "INVITE"
    ACK = "ACK"
    BYE = "BYE"
    CANCEL = "CANCEL"
    REGISTER = "REGISTER"
    OPTIONS = "OPTIONS"
    INFO = "INFO"
    PRACK = "PRACK"
    UPDATE = "UPDATE"
    REFER = "REFER"
    NOTIFY = "NOTIFY"
    SUBSCRIBE = "SUBSCRIBE"


class SipResponseCode(int, Enum):
    """SIP response code enumeration"""
    # 1xx Provisional
    TRYING = 100
    RINGING = 180
    SESSION_PROGRESS = 183
    
    # 2xx Success
    OK = 200
    ACCEPTED = 202
    
    # 3xx Redirection
    MULTIPLE_CHOICES = 300
    MOVED_PERMANENTLY = 301
    MOVED_TEMPORARILY = 302
    
    # 4xx Client Error
    BAD_REQUEST = 400
    UNAUTHORIZED = 401
    FORBIDDEN = 403
    NOT_FOUND = 404
    METHOD_NOT_ALLOWED = 405
    PROXY_AUTHENTICATION_REQUIRED = 407
    REQUEST_TIMEOUT = 408
    GONE = 410
    REQUEST_ENTITY_TOO_LARGE = 413
    REQUEST_URI_TOO_LARGE = 414
    UNSUPPORTED_MEDIA_TYPE = 415
    UNSUPPORTED_URI_SCHEME = 416
    BAD_EXTENSION = 420
    EXTENSION_REQUIRED = 421
    INTERVAL_TOO_BRIEF = 423
    TEMPORARILY_UNAVAILABLE = 480
    CALL_TRANSACTION_DOES_NOT_EXIST = 481
    LOOP_DETECTED = 482
    TOO_MANY_HOPS = 483
    ADDRESS_INCOMPLETE = 484
    AMBIGUOUS = 485
    BUSY_HERE = 486
    REQUEST_TERMINATED = 487
    NOT_ACCEPTABLE_HERE = 488
    BAD_EVENT = 489
    REQUEST_PENDING = 491
    UNDECIPHERABLE = 493
    
    # 5xx Server Error
    INTERNAL_SERVER_ERROR = 500
    NOT_IMPLEMENTED = 501
    BAD_GATEWAY = 502
    SERVICE_UNAVAILABLE = 503
    SERVER_TIMEOUT = 504
    VERSION_NOT_SUPPORTED = 505
    MESSAGE_TOO_LARGE = 513
    
    # 6xx Global Failure
    BUSY_EVERYWHERE = 600
    DECLINE = 603
    DOES_NOT_EXIST_ANYWHERE = 604
    NOT_ACCEPTABLE = 606


@dataclass
class SipUri:
    """SIP URI representation"""
    scheme: str  # sip or sips
    user: Optional[str] = None
    password: Optional[str] = None
    host: str = ""
    port: Optional[int] = None
    parameters: Dict[str, str] = None
    headers: Dict[str, str] = None
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}
        if self.headers is None:
            self.headers = {}
    
    def __str__(self):
        uri = f"{self.scheme}:"
        if self.user:
            if self.password:
                uri += f"{self.user}:{self.password}@"
            else:
                uri += f"{self.user}@"
        uri += self.host
        if self.port:
            uri += f":{self.port}"
        
        if self.parameters:
            for key, value in self.parameters.items():
                uri += f";{key}"
                if value:
                    uri += f"={value}"
        
        if self.headers:
            header_list = [f"{key}={value}" for key, value in self.headers.items()]
            uri += "?" + "&".join(header_list)
        
        return uri
    
    @classmethod
    def parse(cls, uri_string: str) -> 'SipUri':
        """Parse SIP URI from string"""
        # Basic URI parsing - can be enhanced
        match = re.match(r'^(sips?):(([^:@]+)(:([^@]+))?@)?([^:;?]+)(:(\d+))?([^?]*)?(\?(.*))?$', uri_string)
        if not match:
            raise ValueError(f"Invalid SIP URI: {uri_string}")
        
        scheme = match.group(1)
        user = match.group(3)
        password = match.group(5)
        host = match.group(6)
        port = int(match.group(8)) if match.group(8) else None
        
        return cls(
            scheme=scheme,
            user=user,
            password=password,
            host=host,
            port=port
        )


@dataclass
class SipHeader:
    """SIP header representation"""
    name: str
    value: str
    parameters: Dict[str, str] = None
    
    def __post_init__(self):
        if self.parameters is None:
            self.parameters = {}
    
    def __str__(self):
        header = f"{self.name}: {self.value}"
        if self.parameters:
            for key, value in self.parameters.items():
                header += f";{key}"
                if value:
                    header += f"={value}"
        return header


@dataclass
class SipMessage:
    """SIP message representation"""
    method: Optional[str] = None  # For requests
    uri: Optional[SipUri] = None  # For requests
    status_code: Optional[int] = None  # For responses
    reason_phrase: Optional[str] = None  # For responses
    version: str = "SIP/2.0"
    headers: Dict[str, SipHeader] = None
    body: str = ""
    
    def __post_init__(self):
        if self.headers is None:
            self.headers = {}
    
    @property
    def is_request(self) -> bool:
        return self.method is not None
    
    @property
    def is_response(self) -> bool:
        return self.status_code is not None
    
    def get_header(self, name: str) -> Optional[SipHeader]:
        """Get header by name (case-insensitive)"""
        name_lower = name.lower()
        for header_name, header in self.headers.items():
            if header_name.lower() == name_lower:
                return header
        return None
    
    def add_header(self, name: str, value: str, parameters: Dict[str, str] = None):
        """Add a header to the message"""
        self.headers[name] = SipHeader(name, value, parameters or {})
    
    def __str__(self):
        """Convert SIP message to string"""
        lines = []
        
        # Start line
        if self.is_request:
            lines.append(f"{self.method} {self.uri} {self.version}")
        else:
            lines.append(f"{self.version} {self.status_code} {self.reason_phrase}")
        
        # Headers
        for header in self.headers.values():
            lines.append(str(header))
        
        # Empty line
        lines.append("")
        
        # Body
        if self.body:
            lines.append(self.body)
        
        return "\r\n".join(lines)


class SipMessageParser:
    """SIP message parser"""
    
    @staticmethod
    def parse(data: str) -> SipMessage:
        """Parse SIP message from string"""
        lines = data.split('\r\n')
        if not lines:
            raise ValueError("Empty SIP message")
        
        # Parse start line
        start_line = lines[0]
        message = SipMessage()
        
        if start_line.startswith('SIP/2.0'):
            # Response
            parts = start_line.split(' ', 2)
            message.version = parts[0]
            message.status_code = int(parts[1])
            message.reason_phrase = parts[2] if len(parts) > 2 else ""
        else:
            # Request
            parts = start_line.split(' ')
            message.method = parts[0]
            message.uri = SipUri.parse(parts[1])
            message.version = parts[2]
        
        # Parse headers
        header_end = 1
        for i, line in enumerate(lines[1:], 1):
            if not line.strip():
                header_end = i + 1
                break
            
            # Parse header
            if ':' in line:
                name, value = line.split(':', 1)
                name = name.strip()
                value = value.strip()
                
                # Parse parameters
                parameters = {}
                if ';' in value:
                    value_parts = value.split(';')
                    value = value_parts[0].strip()
                    for param in value_parts[1:]:
                        if '=' in param:
                            param_name, param_value = param.split('=', 1)
                            parameters[param_name.strip()] = param_value.strip()
                        else:
                            parameters[param.strip()] = ""
                
                message.add_header(name, value, parameters)
        
        # Parse body
        if header_end < len(lines):
            message.body = '\r\n'.join(lines[header_end:])
        
        return message


class SipTransaction:
    """SIP transaction handling"""
    
    def __init__(self, transaction_id: str, method: str, is_server: bool = False):
        self.transaction_id = transaction_id
        self.method = method
        self.is_server = is_server
        self.state = "TRYING" if is_server else "CALLING"
        self.messages: List[SipMessage] = []
        self.created_at = time.time()
        self.last_activity = time.time()
    
    def add_message(self, message: SipMessage):
        """Add message to transaction"""
        self.messages.append(message)
        self.last_activity = time.time()
    
    def is_expired(self, timeout: int = 32) -> bool:
        """Check if transaction is expired"""
        return time.time() - self.last_activity > timeout


class SipDialog:
    """SIP dialog handling"""
    
    def __init__(self, call_id: str, from_tag: str, to_tag: str = None):
        self.call_id = call_id
        self.from_tag = from_tag
        self.to_tag = to_tag
        self.state = "EARLY"
        self.local_cseq = 1
        self.remote_cseq = 0
        self.route_set: List[SipUri] = []
        self.created_at = time.time()
        self.last_activity = time.time()
    
    @property
    def dialog_id(self) -> str:
        """Get dialog ID"""
        return f"{self.call_id}:{self.from_tag}:{self.to_tag or ''}"
    
    def update_activity(self):
        """Update last activity timestamp"""
        self.last_activity = time.time()


class SipServer:
    """SIP server implementation"""
    
    def __init__(self, host: str = "0.0.0.0", port: int = 5060, transport: str = "UDP"):
        self.host = host
        self.port = port
        self.transport = transport.upper()
        self.running = False
        
        # Storage
        self.transactions: Dict[str, SipTransaction] = {}
        self.dialogs: Dict[str, SipDialog] = {}
        self.registrations: Dict[str, Dict] = {}
        
        # Event handlers
        self.message_handlers: Dict[str, Callable] = {}
        self.response_handlers: Dict[int, Callable] = {}
        
        # Socket
        self.socket = None
        self.server_task = None
    
    def add_message_handler(self, method: str, handler: Callable):
        """Add message handler for specific SIP method"""
        self.message_handlers[method] = handler
    
    def add_response_handler(self, status_code: int, handler: Callable):
        """Add response handler for specific status code"""
        self.response_handlers[status_code] = handler
    
    async def start(self):
        """Start SIP server"""
        if self.running:
            return
        
        logger.info("Starting SIP server", host=self.host, port=self.port, transport=self.transport)
        
        if self.transport == "UDP":
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind((self.host, self.port))
            self.socket.setblocking(False)
            
            self.server_task = asyncio.create_task(self._udp_server_loop())
        else:
            raise NotImplementedError(f"Transport {self.transport} not implemented")
        
        self.running = True
        logger.info("SIP server started successfully")
    
    async def stop(self):
        """Stop SIP server"""
        if not self.running:
            return
        
        logger.info("Stopping SIP server")
        self.running = False
        
        if self.server_task:
            self.server_task.cancel()
            try:
                await self.server_task
            except asyncio.CancelledError:
                pass
        
        if self.socket:
            self.socket.close()
        
        logger.info("SIP server stopped")
    
    async def _udp_server_loop(self):
        """UDP server main loop"""
        loop = asyncio.get_event_loop()
        
        while self.running:
            try:
                data, addr = await loop.sock_recvfrom(self.socket, 65536)
                asyncio.create_task(self._handle_message(data.decode('utf-8'), addr))
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error("Error in UDP server loop", error=str(e))
    
    async def _handle_message(self, data: str, addr: Tuple[str, int]):
        """Handle incoming SIP message"""
        try:
            message = SipMessageParser.parse(data)
            logger.debug("Received SIP message", method=message.method, addr=addr)
            
            if message.is_request:
                await self._handle_request(message, addr)
            else:
                await self._handle_response(message, addr)
                
        except Exception as e:
            logger.error("Error handling SIP message", error=str(e), data=data[:200])
    
    async def _handle_request(self, message: SipMessage, addr: Tuple[str, int]):
        """Handle SIP request"""
        # Get transaction ID
        via_header = message.get_header("Via")
        branch = via_header.parameters.get("branch", "") if via_header else ""
        transaction_id = f"{branch}:{message.method}"
        
        # Create or get transaction
        if transaction_id not in self.transactions:
            self.transactions[transaction_id] = SipTransaction(
                transaction_id, message.method, is_server=True
            )
        
        transaction = self.transactions[transaction_id]
        transaction.add_message(message)
        
        # Handle specific methods
        if message.method in self.message_handlers:
            await self.message_handlers[message.method](message, addr, transaction)
        else:
            # Send 501 Not Implemented
            response = self._create_response(message, SipResponseCode.NOT_IMPLEMENTED)
            await self._send_response(response, addr)
    
    async def _handle_response(self, message: SipMessage, addr: Tuple[str, int]):
        """Handle SIP response"""
        # Handle specific response codes
        if message.status_code in self.response_handlers:
            await self.response_handlers[message.status_code](message, addr)
    
    def _create_response(self, request: SipMessage, status_code: SipResponseCode, 
                        reason_phrase: str = None) -> SipMessage:
        """Create SIP response from request"""
        if reason_phrase is None:
            reason_phrase = {
                100: "Trying",
                180: "Ringing",
                200: "OK",
                400: "Bad Request",
                401: "Unauthorized",
                403: "Forbidden",
                404: "Not Found",
                486: "Busy Here",
                501: "Not Implemented"
            }.get(status_code, "Unknown")
        
        response = SipMessage(
            status_code=status_code,
            reason_phrase=reason_phrase
        )
        
        # Copy required headers
        for header_name in ["Via", "From", "To", "Call-ID", "CSeq"]:
            header = request.get_header(header_name)
            if header:
                response.headers[header_name] = header
        
        # Add server header
        response.add_header("Server", f"{settings.APP_NAME}/{settings.APP_VERSION}")
        
        return response
    
    async def _send_response(self, response: SipMessage, addr: Tuple[str, int]):
        """Send SIP response"""
        data = str(response).encode('utf-8')
        await asyncio.get_event_loop().sock_sendto(self.socket, data, addr)
        logger.debug("Sent SIP response", status=response.status_code, addr=addr)
    
    def cleanup_expired_transactions(self):
        """Clean up expired transactions"""
        expired = [tid for tid, t in self.transactions.items() if t.is_expired()]
        for tid in expired:
            del self.transactions[tid]
        
        if expired:
            logger.debug("Cleaned up expired transactions", count=len(expired))


# Global SIP server instance
sip_server = SipServer(
    host=settings.HOST,
    port=settings.SIP_PORT,
    transport=settings.SIP_TRANSPORT
)