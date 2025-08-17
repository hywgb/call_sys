"""
Call Management Service
"""
import asyncio
import uuid
from datetime import datetime
from typing import Dict, Optional, List
from sqlalchemy.orm import Session
import structlog

from backend.core.database import get_db_context
from backend.core.sip import SipServer, SipMessage, SipResponseCode, SipMethod
from backend.apps.calls.models import CallRecord, ActiveCall, CallDirection, CallStatus
from backend.apps.devices.models import Device, DeviceStatus
from backend.apps.accounts.models import User

logger = structlog.get_logger()


class CallManager:
    """Call management service"""
    
    def __init__(self, sip_server: SipServer):
        self.sip_server = sip_server
        self.active_calls: Dict[str, ActiveCall] = {}
        
        # Register SIP message handlers
        self.sip_server.add_message_handler(SipMethod.INVITE, self.handle_invite)
        self.sip_server.add_message_handler(SipMethod.ACK, self.handle_ack)
        self.sip_server.add_message_handler(SipMethod.BYE, self.handle_bye)
        self.sip_server.add_message_handler(SipMethod.CANCEL, self.handle_cancel)
        self.sip_server.add_message_handler(SipMethod.REGISTER, self.handle_register)
        self.sip_server.add_message_handler(SipMethod.OPTIONS, self.handle_options)
    
    async def handle_invite(self, message: SipMessage, addr, transaction):
        """Handle INVITE request"""
        logger.info("Handling INVITE request", call_id=message.get_header("Call-ID").value)
        
        try:
            # Extract call information
            from_header = message.get_header("From")
            to_header = message.get_header("To")
            call_id_header = message.get_header("Call-ID")
            
            if not all([from_header, to_header, call_id_header]):
                response = self.sip_server._create_response(message, SipResponseCode.BAD_REQUEST)
                await self.sip_server._send_response(response, addr)
                return
            
            call_id = call_id_header.value
            caller_number = self._extract_number_from_uri(from_header.value)
            called_number = self._extract_number_from_uri(to_header.value)
            
            # Check if called number exists and is available
            with get_db_context() as db:
                called_device = db.query(Device).filter(
                    Device.sip_username == called_number,
                    Device.is_enabled == True
                ).first()
                
                if not called_device:
                    response = self.sip_server._create_response(message, SipResponseCode.NOT_FOUND)
                    await self.sip_server._send_response(response, addr)
                    return
                
                if called_device.status == DeviceStatus.BUSY:
                    response = self.sip_server._create_response(message, SipResponseCode.BUSY_HERE)
                    await self.sip_server._send_response(response, addr)
                    return
                
                # Create active call record
                active_call = ActiveCall(
                    call_id=call_id,
                    caller_number=caller_number,
                    called_number=called_number,
                    direction=CallDirection.INBOUND,
                    status=CallStatus.INITIATED,
                    start_time=datetime.utcnow(),
                    sip_call_id=call_id
                )
                
                db.add(active_call)
                db.commit()
                db.refresh(active_call)
                
                self.active_calls[call_id] = active_call
            
            # Send 100 Trying
            trying_response = self.sip_server._create_response(message, SipResponseCode.TRYING)
            await self.sip_server._send_response(trying_response, addr)
            
            # Simulate ringing (in real implementation, would forward to device)
            await asyncio.sleep(1)
            
            # Send 180 Ringing
            ringing_response = self.sip_server._create_response(message, SipResponseCode.RINGING)
            await self.sip_server._send_response(ringing_response, addr)
            
            # Update call status
            with get_db_context() as db:
                active_call = db.query(ActiveCall).filter(ActiveCall.call_id == call_id).first()
                if active_call:
                    active_call.status = CallStatus.RINGING
                    active_call.last_update = datetime.utcnow()
                    db.commit()
            
            # Simulate call answer after 3 seconds (in real implementation, would wait for device response)
            await asyncio.sleep(3)
            
            # Send 200 OK
            ok_response = self.sip_server._create_response(message, SipResponseCode.OK)
            # Add Contact header
            ok_response.add_header("Contact", f"<sip:{called_number}@{self.sip_server.host}:{self.sip_server.port}>")
            # Add SDP body for media negotiation
            ok_response.body = self._create_sdp_answer()
            ok_response.add_header("Content-Type", "application/sdp")
            ok_response.add_header("Content-Length", str(len(ok_response.body)))
            
            await self.sip_server._send_response(ok_response, addr)
            
            # Update call status to answered
            with get_db_context() as db:
                active_call = db.query(ActiveCall).filter(ActiveCall.call_id == call_id).first()
                if active_call:
                    active_call.status = CallStatus.ANSWERED
                    active_call.last_update = datetime.utcnow()
                    db.commit()
            
            logger.info("Call answered successfully", call_id=call_id)
            
        except Exception as e:
            logger.error("Error handling INVITE", error=str(e))
            response = self.sip_server._create_response(message, SipResponseCode.INTERNAL_SERVER_ERROR)
            await self.sip_server._send_response(response, addr)
    
    async def handle_ack(self, message: SipMessage, addr, transaction):
        """Handle ACK request"""
        call_id = message.get_header("Call-ID").value
        logger.info("Handling ACK request", call_id=call_id)
        
        # Update call status to confirmed
        with get_db_context() as db:
            active_call = db.query(ActiveCall).filter(ActiveCall.call_id == call_id).first()
            if active_call:
                active_call.status = CallStatus.ANSWERED
                active_call.last_update = datetime.utcnow()
                db.commit()
    
    async def handle_bye(self, message: SipMessage, addr, transaction):
        """Handle BYE request"""
        call_id = message.get_header("Call-ID").value
        logger.info("Handling BYE request", call_id=call_id)
        
        try:
            # Send 200 OK response
            response = self.sip_server._create_response(message, SipResponseCode.OK)
            await self.sip_server._send_response(response, addr)
            
            # End the call
            await self._end_call(call_id, CallStatus.COMPLETED)
            
        except Exception as e:
            logger.error("Error handling BYE", error=str(e))
    
    async def handle_cancel(self, message: SipMessage, addr, transaction):
        """Handle CANCEL request"""
        call_id = message.get_header("Call-ID").value
        logger.info("Handling CANCEL request", call_id=call_id)
        
        try:
            # Send 200 OK response
            response = self.sip_server._create_response(message, SipResponseCode.OK)
            await self.sip_server._send_response(response, addr)
            
            # Cancel the call
            await self._end_call(call_id, CallStatus.CANCELLED)
            
        except Exception as e:
            logger.error("Error handling CANCEL", error=str(e))
    
    async def handle_register(self, message: SipMessage, addr, transaction):
        """Handle REGISTER request"""
        logger.info("Handling REGISTER request", addr=addr)
        
        try:
            # Extract registration information
            to_header = message.get_header("To")
            contact_header = message.get_header("Contact")
            expires_header = message.get_header("Expires")
            
            if not to_header:
                response = self.sip_server._create_response(message, SipResponseCode.BAD_REQUEST)
                await self.sip_server._send_response(response, addr)
                return
            
            user_uri = to_header.value
            username = self._extract_number_from_uri(user_uri)
            expires = int(expires_header.value) if expires_header else 3600
            
            # Check if device exists and update registration
            with get_db_context() as db:
                device = db.query(Device).filter(
                    Device.sip_username == username,
                    Device.is_enabled == True
                ).first()
                
                if not device:
                    # Send 404 Not Found
                    response = self.sip_server._create_response(message, SipResponseCode.NOT_FOUND)
                    await self.sip_server._send_response(response, addr)
                    return
                
                # Update device registration
                if expires > 0:
                    device.status = DeviceStatus.ONLINE
                    device.ip_address = addr[0]
                    device.last_registration = datetime.utcnow()
                    device.registration_expires = expires
                    
                    # Store registration in SIP server
                    self.sip_server.registrations[username] = {
                        'contact': contact_header.value if contact_header else f"sip:{username}@{addr[0]}:{addr[1]}",
                        'expires': expires,
                        'registered_at': datetime.utcnow(),
                        'address': addr
                    }
                    
                    logger.info("Device registered", username=username, addr=addr, expires=expires)
                else:
                    # Unregister
                    device.status = DeviceStatus.OFFLINE
                    if username in self.sip_server.registrations:
                        del self.sip_server.registrations[username]
                    
                    logger.info("Device unregistered", username=username)
                
                db.commit()
            
            # Send 200 OK response
            response = self.sip_server._create_response(message, SipResponseCode.OK)
            response.add_header("Expires", str(expires))
            if contact_header:
                response.add_header("Contact", contact_header.value)
            
            await self.sip_server._send_response(response, addr)
            
        except Exception as e:
            logger.error("Error handling REGISTER", error=str(e))
            response = self.sip_server._create_response(message, SipResponseCode.INTERNAL_SERVER_ERROR)
            await self.sip_server._send_response(response, addr)
    
    async def handle_options(self, message: SipMessage, addr, transaction):
        """Handle OPTIONS request"""
        logger.debug("Handling OPTIONS request", addr=addr)
        
        # Send 200 OK with supported methods
        response = self.sip_server._create_response(message, SipResponseCode.OK)
        response.add_header("Allow", "INVITE, ACK, BYE, CANCEL, OPTIONS, REGISTER, INFO")
        response.add_header("Accept", "application/sdp")
        response.add_header("Accept-Language", "en")
        
        await self.sip_server._send_response(response, addr)
    
    async def _end_call(self, call_id: str, status: CallStatus):
        """End an active call"""
        try:
            with get_db_context() as db:
                # Get active call
                active_call = db.query(ActiveCall).filter(ActiveCall.call_id == call_id).first()
                if not active_call:
                    return
                
                # Calculate duration
                end_time = datetime.utcnow()
                duration = int((end_time - active_call.start_time).total_seconds())
                
                # Create call record
                call_record = CallRecord(
                    call_id=call_id,
                    user_id=active_call.caller_user_id or active_call.called_user_id,
                    device_id=active_call.caller_device_id or active_call.called_device_id,
                    caller_number=active_call.caller_number,
                    called_number=active_call.called_number,
                    direction=active_call.direction,
                    status=status,
                    start_time=active_call.start_time,
                    end_time=end_time,
                    duration=duration,
                    billable_duration=max(0, duration - 60) if status == CallStatus.COMPLETED else 0,  # First minute free
                    sip_call_id=active_call.sip_call_id
                )
                
                db.add(call_record)
                db.delete(active_call)
                db.commit()
                
                # Remove from active calls
                if call_id in self.active_calls:
                    del self.active_calls[call_id]
                
                logger.info("Call ended", call_id=call_id, status=status.value, duration=duration)
                
        except Exception as e:
            logger.error("Error ending call", call_id=call_id, error=str(e))
    
    def _extract_number_from_uri(self, uri_string: str) -> str:
        """Extract number from SIP URI"""
        # Simple extraction - can be enhanced
        if '<' in uri_string and '>' in uri_string:
            uri_string = uri_string.split('<')[1].split('>')[0]
        
        if '@' in uri_string:
            return uri_string.split('@')[0].replace('sip:', '').replace('sips:', '')
        
        return uri_string.replace('sip:', '').replace('sips:', '')
    
    def _create_sdp_answer(self) -> str:
        """Create SDP answer for media negotiation"""
        # Basic SDP - in real implementation would negotiate codecs properly
        return """v=0
o=VoIPSystem 123456 654321 IN IP4 192.168.1.100
s=VoIP Session
c=IN IP4 192.168.1.100
t=0 0
m=audio 10000 RTP/AVP 0 8
a=rtpmap:0 PCMU/8000
a=rtpmap:8 PCMA/8000
a=sendrecv
"""
    
    async def start(self):
        """Start call manager"""
        logger.info("Starting call manager")
        await self.sip_server.start()
        
        # Start cleanup task
        asyncio.create_task(self._cleanup_task())
        
        logger.info("Call manager started")
    
    async def stop(self):
        """Stop call manager"""
        logger.info("Stopping call manager")
        await self.sip_server.stop()
        logger.info("Call manager stopped")
    
    async def _cleanup_task(self):
        """Periodic cleanup task"""
        while self.sip_server.running:
            try:
                # Clean up expired transactions
                self.sip_server.cleanup_expired_transactions()
                
                # Clean up expired registrations
                expired_registrations = []
                for username, reg_info in self.sip_server.registrations.items():
                    if (datetime.utcnow() - reg_info['registered_at']).total_seconds() > reg_info['expires']:
                        expired_registrations.append(username)
                
                for username in expired_registrations:
                    del self.sip_server.registrations[username]
                    logger.debug("Registration expired", username=username)
                
                await asyncio.sleep(30)  # Run cleanup every 30 seconds
                
            except Exception as e:
                logger.error("Error in cleanup task", error=str(e))
                await asyncio.sleep(30)