# VOS3000-Inspired VoIP System

A modern VoIP (Voice over IP) system inspired by the VOS3000 virtual operation support system, designed for small to medium-scale VoIP operations.

## Project Overview

This project aims to develop a comprehensive VoIP system with the following core features:

### Core Capabilities
- SIP and H.323 protocol support
- High-concurrency call handling (up to 5,000 concurrent calls)
- User account management with authentication
- Call routing and media forwarding
- Billing and package management
- Real-time monitoring and reporting
- Web-based management interface

### System Architecture
- **Backend**: Python-based microservices architecture
- **Database**: PostgreSQL for data persistence
- **Message Queue**: Redis for real-time communication
- **Web Interface**: React-based management dashboard
- **API**: RESTful API with JWT authentication

### Key Features
1. **Account Management**: User registration, authentication, and profile management
2. **Device Management**: SIP phone and gateway management
3. **Call Management**: Call routing, media handling, and recording
4. **Billing System**: Flexible billing models with real-time charging
5. **Reporting**: Comprehensive call detail records and analytics
6. **System Administration**: User management and system monitoring

## Development Status

This project is currently in active development. See the comprehensive VOS3000 research report (`VOS3000_comprehensive_research_report.md`) for detailed system analysis and feature specifications.

## Getting Started

### Prerequisites
- Python 3.9+
- PostgreSQL 12+
- Redis 6+
- Node.js 16+ (for web interface)

### Installation
```bash
# Clone the repository
git clone <repository-url>
cd call_sys

# Install backend dependencies
pip install -r requirements.txt

# Install frontend dependencies
cd web-interface
npm install

# Set up database
python manage.py migrate

# Start development servers
python manage.py runserver  # Backend API
npm start  # Frontend (in web-interface directory)
```

## Documentation

- [VOS3000 Research Report](VOS3000_comprehensive_research_report.md) - Comprehensive analysis of the VOS3000 system
- [API Documentation](docs/api.md) - RESTful API reference
- [Deployment Guide](docs/deployment.md) - Production deployment instructions

## License

This project is licensed under the MIT License - see the LICENSE file for details.
