# VoIP System API Documentation

## Overview

The VoIP System provides a comprehensive RESTful API for managing users, devices, calls, and billing in a VoIP environment. The API is built using FastAPI and follows OpenAPI 3.0 specifications.

## Base URL

```
http://localhost:8000
```

## Authentication

The API uses JWT (JSON Web Token) authentication. Include the token in the Authorization header:

```
Authorization: Bearer <your-access-token>
```

### Obtaining Tokens

```http
POST /api/v1/accounts/login
Content-Type: application/json

{
  "username": "your_username",
  "password": "your_password"
}
```

**Response:**
```json
{
  "access_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "refresh_token": "eyJ0eXAiOiJKV1QiLCJhbGciOiJIUzI1NiJ9...",
  "token_type": "bearer",
  "expires_in": 1800,
  "user": {
    "id": 1,
    "username": "admin",
    "email": "admin@example.com",
    "full_name": "System Administrator",
    "role": "admin",
    "status": "active",
    "balance": "100.0000",
    "currency": "USD"
  }
}
```

## API Endpoints

### Account Management

#### Login
- **POST** `/api/v1/accounts/login`
- **Description:** Authenticate user and obtain access tokens

#### Logout
- **POST** `/api/v1/accounts/logout`
- **Description:** Invalidate current session
- **Authentication:** Required

#### Get Current User
- **GET** `/api/v1/accounts/me`
- **Description:** Get current authenticated user information
- **Authentication:** Required

#### Update Current User
- **PUT** `/api/v1/accounts/me`
- **Description:** Update current user information
- **Authentication:** Required

#### List Users
- **GET** `/api/v1/accounts/users`
- **Description:** List all users (operators and admins only)
- **Authentication:** Required (Operator/Admin)
- **Query Parameters:**
  - `page` (integer): Page number (default: 1)
  - `per_page` (integer): Items per page (default: 50)
  - `role` (string): Filter by user role
  - `status` (string): Filter by user status
  - `search` (string): Search in username, email, or full name

#### Register User
- **POST** `/api/v1/accounts/register`
- **Description:** Register a new user (operators and admins only)
- **Authentication:** Required (Operator/Admin)

#### Change Password
- **POST** `/api/v1/accounts/change-password`
- **Description:** Change current user's password
- **Authentication:** Required

### Device Management

#### List Devices
- **GET** `/api/v1/devices/`
- **Description:** List devices (placeholder)
- **Authentication:** Required

#### Create Device
- **POST** `/api/v1/devices/`
- **Description:** Create new device (placeholder)
- **Authentication:** Required

### Call Management

#### List Calls
- **GET** `/api/v1/calls/`
- **Description:** List call records (placeholder)
- **Authentication:** Required

#### List Active Calls
- **GET** `/api/v1/calls/active`
- **Description:** List currently active calls (placeholder)
- **Authentication:** Required

### Billing Management

#### List Billing Records
- **GET** `/api/v1/billing/`
- **Description:** List billing records (placeholder)
- **Authentication:** Required

#### List Packages
- **GET** `/api/v1/billing/packages`
- **Description:** List available packages (placeholder)
- **Authentication:** Required

## System Endpoints

### Health Check
- **GET** `/health`
- **Description:** Check system health status
- **Authentication:** Not required

**Response:**
```json
{
  "status": "healthy",
  "database": "connected",
  "redis": "connected",
  "sip_server": "running",
  "version": "1.0.0",
  "active_calls": 0,
  "registrations": 0
}
```

### System Status
- **GET** `/status`
- **Description:** Detailed system status information
- **Authentication:** Not required

**Response:**
```json
{
  "sip_server": {
    "running": true,
    "host": "0.0.0.0",
    "port": 5060,
    "transport": "UDP",
    "active_transactions": 0,
    "active_dialogs": 0,
    "registrations": 0
  },
  "call_manager": {
    "active_calls": 0,
    "call_ids": []
  },
  "database": {
    "connected": true
  },
  "redis": {
    "connected": true
  }
}
```

## Error Responses

The API returns standard HTTP status codes and JSON error responses:

```json
{
  "detail": "Error description"
}
```

### Common Status Codes

- `200` - Success
- `201` - Created
- `400` - Bad Request
- `401` - Unauthorized
- `403` - Forbidden
- `404` - Not Found
- `422` - Validation Error
- `500` - Internal Server Error

## Data Models

### User
```json
{
  "id": 1,
  "username": "john_doe",
  "email": "john@example.com",
  "full_name": "John Doe",
  "role": "user",
  "status": "active",
  "is_verified": true,
  "balance": "50.0000",
  "credit_limit": "0.0000",
  "currency": "USD",
  "phone": "+1234567890",
  "address": "123 Main St",
  "company": "Example Corp",
  "created_at": "2024-01-01T00:00:00Z",
  "updated_at": "2024-01-01T00:00:00Z",
  "last_login": "2024-01-01T00:00:00Z"
}
```

### Device
```json
{
  "id": 1,
  "user_id": 1,
  "name": "John's Phone",
  "device_type": "sip_phone",
  "sip_username": "1001",
  "sip_domain": "example.com",
  "status": "online",
  "is_enabled": true,
  "ip_address": "192.168.1.100",
  "port": 5060,
  "last_registration": "2024-01-01T00:00:00Z"
}
```

### Call Record
```json
{
  "id": 1,
  "call_id": "unique-call-id-123",
  "user_id": 1,
  "device_id": 1,
  "caller_number": "1001",
  "called_number": "1002",
  "direction": "outbound",
  "status": "completed",
  "start_time": "2024-01-01T10:00:00Z",
  "end_time": "2024-01-01T10:05:30Z",
  "duration": 330,
  "billable_duration": 270,
  "cost": "0.1350",
  "rate": "0.0300"
}
```

## SIP Protocol Support

The system supports the following SIP methods:

- `INVITE` - Initiate a call
- `ACK` - Acknowledge response
- `BYE` - Terminate a call
- `CANCEL` - Cancel a pending request
- `REGISTER` - Register a device
- `OPTIONS` - Query capabilities

### SIP Registration

Devices can register using standard SIP REGISTER messages:

```
REGISTER sip:example.com SIP/2.0
Via: SIP/2.0/UDP 192.168.1.100:5060;branch=z9hG4bK-123
From: <sip:1001@example.com>;tag=abc123
To: <sip:1001@example.com>
Call-ID: unique-call-id@192.168.1.100
CSeq: 1 REGISTER
Contact: <sip:1001@192.168.1.100:5060>
Expires: 3600
Content-Length: 0
```

## Rate Limiting

API requests are rate-limited to prevent abuse. Current limits:

- Authentication endpoints: 10 requests per minute
- General API endpoints: 1000 requests per hour
- System status endpoints: No limit

## WebSocket Support

Real-time updates for call events and system status will be available via WebSocket connections (planned for future release).

## SDK and Libraries

Official SDKs will be available for:
- Python
- JavaScript/Node.js
- PHP
- Java

## Support

For API support and questions:
- Email: api-support@voipsystem.com
- Documentation: https://docs.voipsystem.com
- GitHub Issues: https://github.com/voipsystem/api/issues