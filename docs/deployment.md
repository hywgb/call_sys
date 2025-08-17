# VoIP System Deployment Guide

## Overview

This guide covers the deployment of the VoIP System in production environments. The system consists of a FastAPI backend with SIP server capabilities and a React frontend for management.

## System Requirements

### Minimum Requirements

- **CPU**: 2 cores, 2.4GHz
- **RAM**: 4GB
- **Storage**: 20GB available space
- **Network**: 100Mbps connection
- **OS**: Ubuntu 20.04 LTS or CentOS 8

### Recommended Requirements

- **CPU**: 4+ cores, 3.0GHz
- **RAM**: 8GB+
- **Storage**: 50GB+ SSD
- **Network**: 1Gbps connection
- **OS**: Ubuntu 22.04 LTS

### For High-Volume Deployments

- **CPU**: 8+ cores, 3.2GHz+
- **RAM**: 16GB+
- **Storage**: 100GB+ NVMe SSD
- **Network**: 10Gbps connection
- **Load Balancer**: Required for multiple instances

## Prerequisites

### Software Dependencies

1. **Python 3.9+**
2. **Node.js 16+**
3. **PostgreSQL 12+**
4. **Redis 6+**
5. **Nginx** (for reverse proxy)
6. **Supervisor** (for process management)

### Network Configuration

1. **Firewall Ports**:
   - `80/443` - HTTP/HTTPS (web interface)
   - `8000` - API server (internal)
   - `5060` - SIP signaling (UDP/TCP)
   - `10000-20000` - RTP media (UDP)

2. **SIP ALG**: Disable SIP Application Layer Gateway on routers/firewalls

## Installation

### 1. System Preparation

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install system dependencies
sudo apt install -y python3 python3-pip python3-venv nodejs npm postgresql postgresql-contrib redis-server nginx supervisor git

# Create application user
sudo useradd -r -s /bin/bash -d /opt/voip voip
sudo mkdir -p /opt/voip
sudo chown voip:voip /opt/voip
```

### 2. Database Setup

```bash
# Switch to postgres user
sudo -u postgres psql

-- Create database and user
CREATE DATABASE voip_system;
CREATE USER voip_user WITH PASSWORD 'secure_password_here';
GRANT ALL PRIVILEGES ON DATABASE voip_system TO voip_user;
\q
```

### 3. Application Deployment

```bash
# Switch to application user
sudo -u voip -i

# Clone repository
git clone https://github.com/your-org/voip-system.git /opt/voip/app
cd /opt/voip/app

# Create Python virtual environment
python3 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install -r requirements.txt

# Install Node.js dependencies
cd web-interface
npm install
npm run build
cd ..

# Create configuration
cp .env.example .env
# Edit .env with your configuration
```

### 4. Configuration

Edit `/opt/voip/app/.env`:

```bash
# Production settings
DEBUG=false
HOST=127.0.0.1
PORT=8000

# Database
DATABASE_URL=postgresql://voip_user:secure_password_here@localhost:5432/voip_system

# Security - Generate strong secret key
SECRET_KEY=your-super-secure-secret-key-here

# SIP Configuration
SIP_DOMAIN=your-domain.com
SIP_PORT=5060

# Paths
CALL_RECORDING_PATH=/opt/voip/recordings
UPLOAD_PATH=/opt/voip/uploads
LOG_FILE=/opt/voip/logs/app.log

# CORS for production
CORS_ORIGINS=["https://your-domain.com"]
```

### 5. Database Migration

```bash
# Run database migrations
cd /opt/voip/app
source venv/bin/activate
python -c "from backend.core.database import DatabaseManager; DatabaseManager.create_tables()"
```

### 6. Create Required Directories

```bash
sudo mkdir -p /opt/voip/{recordings,uploads,logs}
sudo chown -R voip:voip /opt/voip/
sudo chmod 755 /opt/voip/{recordings,uploads,logs}
```

## Process Management

### Supervisor Configuration

Create `/etc/supervisor/conf.d/voip-system.conf`:

```ini
[program:voip-api]
command=/opt/voip/app/venv/bin/python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000
directory=/opt/voip/app
user=voip
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/opt/voip/logs/api.log
environment=PATH="/opt/voip/app/venv/bin"

[program:voip-worker]
command=/opt/voip/app/venv/bin/celery -A backend.core.celery worker --loglevel=info
directory=/opt/voip/app
user=voip
autostart=true
autorestart=true
redirect_stderr=true
stdout_logfile=/opt/voip/logs/worker.log
environment=PATH="/opt/voip/app/venv/bin"
```

### Start Services

```bash
# Update supervisor configuration
sudo supervisorctl reread
sudo supervisorctl update

# Start services
sudo supervisorctl start voip-api
sudo supervisorctl start voip-worker

# Check status
sudo supervisorctl status
```

## Web Server Configuration

### Nginx Configuration

Create `/etc/nginx/sites-available/voip-system`:

```nginx
server {
    listen 80;
    server_name your-domain.com;
    
    # Redirect HTTP to HTTPS
    return 301 https://$server_name$request_uri;
}

server {
    listen 443 ssl http2;
    server_name your-domain.com;
    
    # SSL Configuration
    ssl_certificate /path/to/your/certificate.crt;
    ssl_certificate_key /path/to/your/private.key;
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;
    
    # Security Headers
    add_header X-Frame-Options DENY;
    add_header X-Content-Type-Options nosniff;
    add_header X-XSS-Protection "1; mode=block";
    add_header Strict-Transport-Security "max-age=63072000; includeSubDomains; preload";
    
    # Frontend (React build)
    location / {
        root /opt/voip/app/web-interface/build;
        try_files $uri $uri/ /index.html;
        
        # Cache static assets
        location ~* \.(js|css|png|jpg|jpeg|gif|ico|svg)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
        }
    }
    
    # API Backend
    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        
        # WebSocket support
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
    }
    
    # System endpoints
    location ~ ^/(health|status)$ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # File uploads
    client_max_body_size 10M;
    
    # Logging
    access_log /var/log/nginx/voip_access.log;
    error_log /var/log/nginx/voip_error.log;
}
```

### Enable Site

```bash
# Enable site
sudo ln -s /etc/nginx/sites-available/voip-system /etc/nginx/sites-enabled/

# Test configuration
sudo nginx -t

# Restart Nginx
sudo systemctl restart nginx
```

## SSL Certificate

### Using Let's Encrypt

```bash
# Install Certbot
sudo apt install certbot python3-certbot-nginx

# Obtain certificate
sudo certbot --nginx -d your-domain.com

# Auto-renewal (already set up by certbot)
sudo systemctl status certbot.timer
```

## Firewall Configuration

### UFW (Ubuntu Firewall)

```bash
# Enable firewall
sudo ufw enable

# Allow SSH
sudo ufw allow ssh

# Allow HTTP/HTTPS
sudo ufw allow 'Nginx Full'

# Allow SIP
sudo ufw allow 5060/udp
sudo ufw allow 5060/tcp

# Allow RTP range
sudo ufw allow 10000:20000/udp

# Check status
sudo ufw status
```

## Monitoring and Logging

### Log Files

- **Application logs**: `/opt/voip/logs/app.log`
- **API server logs**: `/opt/voip/logs/api.log`
- **Worker logs**: `/opt/voip/logs/worker.log`
- **Nginx access logs**: `/var/log/nginx/voip_access.log`
- **Nginx error logs**: `/var/log/nginx/voip_error.log`

### Log Rotation

Create `/etc/logrotate.d/voip-system`:

```
/opt/voip/logs/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 644 voip voip
    postrotate
        supervisorctl restart voip-api voip-worker
    endscript
}
```

### Monitoring Setup

```bash
# Install monitoring tools
sudo apt install htop iotop nethogs

# System metrics
crontab -e
# Add: */5 * * * * /usr/bin/python3 /opt/voip/app/scripts/system_metrics.py
```

## Backup and Recovery

### Database Backup

```bash
#!/bin/bash
# /opt/voip/scripts/backup_db.sh

BACKUP_DIR="/opt/voip/backups"
DATE=$(date +%Y%m%d_%H%M%S)
DB_NAME="voip_system"

mkdir -p $BACKUP_DIR

# Create database backup
pg_dump -h localhost -U voip_user -d $DB_NAME | gzip > $BACKUP_DIR/voip_db_$DATE.sql.gz

# Keep only last 7 days
find $BACKUP_DIR -name "voip_db_*.sql.gz" -mtime +7 -delete
```

### Automated Backups

```bash
# Add to crontab
crontab -e
# Add: 0 2 * * * /opt/voip/scripts/backup_db.sh
```

## Performance Tuning

### PostgreSQL Tuning

Edit `/etc/postgresql/*/main/postgresql.conf`:

```
# Memory
shared_buffers = 256MB
effective_cache_size = 1GB
work_mem = 4MB
maintenance_work_mem = 64MB

# Connections
max_connections = 200

# WAL
wal_buffers = 16MB
checkpoint_completion_target = 0.9
```

### Redis Tuning

Edit `/etc/redis/redis.conf`:

```
# Memory
maxmemory 512mb
maxmemory-policy allkeys-lru

# Persistence
save 900 1
save 300 10
save 60 10000
```

## Scaling

### Horizontal Scaling

1. **Load Balancer**: Use Nginx or HAProxy
2. **Database**: PostgreSQL read replicas
3. **Redis**: Redis Cluster or Sentinel
4. **File Storage**: Shared storage (NFS/GlusterFS)

### Vertical Scaling

1. **CPU**: Increase cores for concurrent calls
2. **RAM**: More memory for caching and buffers
3. **Storage**: SSD for better I/O performance
4. **Network**: Higher bandwidth for media traffic

## Troubleshooting

### Common Issues

1. **SIP Registration Failures**
   - Check firewall settings
   - Verify SIP_DOMAIN configuration
   - Check device credentials

2. **Audio Quality Issues**
   - Verify RTP port range is open
   - Check network latency and packet loss
   - Review codec configuration

3. **Database Connection Issues**
   - Verify PostgreSQL is running
   - Check connection string
   - Review database user permissions

4. **High CPU Usage**
   - Monitor active calls
   - Check for infinite loops in logs
   - Consider scaling up

### Health Checks

```bash
# API health
curl http://localhost:8000/health

# Database connectivity
sudo -u voip psql -h localhost -U voip_user -d voip_system -c "SELECT 1;"

# Redis connectivity
redis-cli ping

# SIP server status
curl http://localhost:8000/status
```

## Security Considerations

1. **Network Security**
   - Use VPN for management access
   - Implement fail2ban for brute force protection
   - Regular security updates

2. **Application Security**
   - Strong JWT secret keys
   - Rate limiting on API endpoints
   - Input validation and sanitization

3. **Data Security**
   - Encrypt sensitive data at rest
   - Use TLS for all communications
   - Regular security audits

## Maintenance

### Regular Tasks

1. **Daily**
   - Check system logs
   - Monitor resource usage
   - Verify backups

2. **Weekly**
   - Update system packages
   - Review security logs
   - Performance analysis

3. **Monthly**
   - Security patches
   - Database maintenance
   - Capacity planning review

### Update Procedure

```bash
# 1. Backup current system
/opt/voip/scripts/backup_db.sh

# 2. Stop services
sudo supervisorctl stop voip-api voip-worker

# 3. Update code
cd /opt/voip/app
git pull origin main

# 4. Update dependencies
source venv/bin/activate
pip install -r requirements.txt

# 5. Run migrations (if any)
python -c "from backend.core.database import DatabaseManager; DatabaseManager.create_tables()"

# 6. Build frontend (if changed)
cd web-interface
npm install
npm run build
cd ..

# 7. Start services
sudo supervisorctl start voip-api voip-worker

# 8. Verify deployment
curl http://localhost:8000/health
```

## Support

For deployment support:
- Documentation: https://docs.voipsystem.com
- Community Forum: https://forum.voipsystem.com
- Professional Support: support@voipsystem.com