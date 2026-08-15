# HOSTINGER VPS DEPLOYMENT GUIDE
**Light Touch Errands - Production Deployment**

---

## 📋 PRE-DEPLOYMENT CHECKLIST

- [ ] VPS 2GB plan purchased on Hostinger
- [ ] SSH key generated and added to Hostinger
- [ ] Domain name configured (DNS pointing to VPS IP)
- [ ] SSL certificate obtained (Let's Encrypt recommended)
- [ ] Admin client IP address noted
- [ ] Admin password created and hashed
- [ ] SMTP credentials from Hostinger configured
- [ ] Google Maps API key ready

---

## 1. INITIAL VPS SETUP (via Hostinger Dashboard)

### 1.1 Connect via SSH
```bash
ssh root@your.vps.ip
# Or with key
ssh -i /path/to/key root@your.vps.ip
```

### 1.2 Update System
```bash
apt-get update
apt-get upgrade -y
apt-get install -y \
    curl \
    wget \
    git \
    build-essential \
    nano
```

### 1.3 Install Docker & Docker Compose
```bash
# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Install Docker Compose
apt-get install -y docker-compose

# Verify installation
docker --version
docker-compose --version

# Start Docker service
systemctl start docker
systemctl enable docker
```

---

## 2. DEPLOY APPLICATION

### 2.1 Clone/Upload Application
```bash
# Option A: Clone from git
cd /opt
git clone https://github.com/yourusername/light-touch-errands.git
cd light-touch-errands

# Option B: Upload via SCP
scp -r local/path/to/light-touch-errands root@your.vps.ip:/opt/
```

### 2.2 Create Environment File
```bash
cd /opt/light-touch-errands

# Copy template
cp .env.example .env

# Edit with your values
nano .env
```

**Critical .env values to set:**

```env
# SMTP Configuration (Hostinger)
SMTP_ADDRESS=your-email@yourdomain.com
SMTP_PASSWORD=your-hostinger-smtp-password
SMTP_PORT=587
SMTP_HOST=mail.yourdomain.com

# Google Maps API
GOOGLE_MAPS_API_KEY=your-actual-api-key

# Admin Security - CHANGE THIS!
ADMIN_PASSWORD_HASH=your-sha256-hash-here
ADMIN_WHITELIST=YOUR.CLIENT.IP.ADDRESS

# Security
DATABASE_RLS_ENABLED=true
TEST_MODE=false
```

**Generate admin password hash:**
```bash
python3 -c "import hashlib; print(hashlib.sha256(b'YourSecurePassword123!').hexdigest())"
```

### 2.3 Set File Permissions
```bash
# Secure ownership
chown -R 1000:1000 /opt/light-touch-errands

# Secure permissions
chmod 750 /opt/light-touch-errands
chmod 600 /opt/light-touch-errands/.env
chmod 700 /opt/light-touch-errands/data

# Protect sensitive files
chmod 600 /opt/light-touch-errands/Dockerfile
chmod 600 /opt/light-touch-errands/nginx.conf
```

### 2.4 Build and Start Docker
```bash
cd /opt/light-touch-errands

# Build image
docker-compose build

# Start services (background)
docker-compose up -d

# Verify running
docker-compose ps

# Check logs
docker-compose logs -f
```

---

## 3. CONFIGURE SSL/HTTPS

### 3.1 Install Certbot (Let's Encrypt)
```bash
apt-get install -y certbot python3-certbot-nginx
```

### 3.2 Generate SSL Certificate
```bash
certbot certonly --standalone \
    -d lighttoucherrands.com \
    -d www.lighttoucherrands.com
```

### 3.3 Update Nginx Configuration
```bash
# Edit nginx.conf
nano /opt/light-touch-errands/nginx.conf

# Uncomment SSL section and update paths:
# ssl_certificate /etc/letsencrypt/live/lighttoucherrands.com/fullchain.pem;
# ssl_certificate_key /etc/letsencrypt/live/lighttoucherrands.com/privkey.pem;
# return 301 https://$host$request_uri;  # Uncomment HTTP redirect
```

### 3.4 Reload Nginx (in container)
```bash
docker-compose exec nginx nginx -s reload
```

### 3.5 Auto-Renew SSL Certificate
```bash
# Create renewal script
cat > /usr/local/bin/renew-ssl.sh << 'EOF'
#!/bin/bash
certbot renew --quiet
docker-compose -f /opt/light-touch-errands/docker-compose.yml exec nginx nginx -s reload
EOF

chmod +x /usr/local/bin/renew-ssl.sh

# Add to crontab
crontab -e

# Add this line (runs daily at 2 AM):
0 2 * * * /usr/local/bin/renew-ssl.sh
```

---

## 4. DATABASE SECURITY & ROW LEVEL SECURITY (RLS)

### 4.1 Enable Row Level Security
```bash
# RLS is enabled via DATABASE_RLS_ENABLED=true in .env
# The database automatically applies RLS on initialization
```

### 4.2 Database Backup Strategy

#### Automated Daily Backups
```bash
# Create backup script
mkdir -p /opt/backups
cat > /usr/local/bin/backup-database.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="/opt/backups"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
CONTAINER_ID=$(docker-compose -f /opt/light-touch-errands/docker-compose.yml ps -q app)

# Create backup
docker exec $CONTAINER_ID cp data/bookings.db /tmp/bookings_$TIMESTAMP.db

# Copy to host
docker cp $CONTAINER_ID:/tmp/bookings_$TIMESTAMP.db $BACKUP_DIR/

# Keep only last 30 days
find $BACKUP_DIR -name "bookings_*.db" -mtime +30 -delete

# Upload to secure storage (optional)
# aws s3 cp $BACKUP_DIR/bookings_$TIMESTAMP.db s3://your-backup-bucket/
EOF

chmod +x /usr/local/bin/backup-database.sh

# Add to crontab (run daily at 3 AM)
# crontab -e
# 0 3 * * * /usr/local/bin/backup-database.sh
```

#### Manual Backup
```bash
# Backup database
docker-compose exec app cp data/bookings.db /tmp/bookings_backup.db
docker cp light-touch-errands_app_1:/tmp/bookings_backup.db ./bookings_backup.db

# Backup all data
tar -czf light-touch-errands-backup-$(date +%Y%m%d).tar.gz \
    -C /opt light-touch-errands/data/

# Restore from backup
tar -xzf light-touch-errands-backup-YYYYMMDD.tar.gz -C /opt
```

---

## 5. SECURE ADMIN ACCESS

### 5.1 IP Whitelisting Configuration

**In .env file:**
```env
# Only allow admin access from specific IP(s)
ADMIN_WHITELIST=YOUR.CLIENT.IP.ADDRESS

# Multiple IPs (comma-separated)
ADMIN_WHITELIST=203.0.113.50,198.51.100.25

# CIDR range (office network)
ADMIN_WHITELIST=203.0.113.0/24

# IMPORTANT: Never use * in production
```

### 5.2 Find Client IP Address
Client should visit: https://www.whatismyipaddress.com/

### 5.3 Test Admin Access
```bash
# From allowed IP only:
curl -X GET http://localhost:8002/admin

# Should be denied from other IPs (403 Forbidden)
```

### 5.4 Change Admin Password Regularly
```bash
# Generate new hash
python3 -c "import hashlib; print(hashlib.sha256(b'NewSecurePassword123!').hexdigest())"

# Update .env
nano .env  # Change ADMIN_PASSWORD_HASH

# Restart app
docker-compose restart app
```

---

## 6. MONITORING & LOGGING

### 6.1 View Logs
```bash
# App logs
docker-compose logs app

# Nginx logs
docker-compose logs nginx

# Follow logs live
docker-compose logs -f app

# Last 100 lines
docker-compose logs --tail=100 app

# Within app container
docker-compose exec app tail -f logs/server.log
docker-compose exec app tail -f logs/errors.log
docker-compose exec app tail -f logs/audit.log
```

### 6.2 Monitor System Resources
```bash
# View resource usage
docker stats

# Check disk space
df -h

# Check memory
free -h

# Check CPU
top
```

### 6.3 Set Up Alerts (Optional)
```bash
# Install Prometheus for monitoring
# Install Grafana for dashboards
# Configure alerts for:
# - High CPU usage (>80%)
# - Low disk space (<10%)
# - Failed admin access attempts
# - Booking creation errors
```

---

## 7. SECURITY HARDENING

### 7.1 Firewall Configuration
```bash
# Install UFW (Uncomplicated Firewall)
apt-get install -y ufw

# Enable firewall
ufw enable

# Allow SSH
ufw allow 22/tcp

# Allow HTTP/HTTPS
ufw allow 80/tcp
ufw allow 443/tcp

# Allow Hostinger services (if needed)
ufw allow 2222/tcp

# Deny all others
ufw default deny incoming
ufw default allow outgoing

# Check rules
ufw status
```

### 7.2 Fail2Ban (Intrusion Prevention)
```bash
# Install Fail2Ban
apt-get install -y fail2ban

# Create config
cat > /etc/fail2ban/jail.local << 'EOF'
[DEFAULT]
bantime = 3600
findtime = 600
maxretry = 5

[sshd]
enabled = true

[nginx-http-auth]
enabled = true

[nginx-limit-req]
enabled = true
EOF

# Restart
systemctl restart fail2ban
systemctl enable fail2ban
```

### 7.3 Regular Security Updates
```bash
# Set up automatic updates
apt-get install -y unattended-upgrades

# Configure
dpkg-reconfigure -plow unattended-upgrades

# Check log
cat /var/log/unattended-upgrades/unattended-upgrades.log
```

---

## 8. MAINTENANCE

### 8.1 Regular Checks (Daily)
```bash
# Check application health
curl http://localhost:8001/health

# Check logs for errors
docker-compose logs --tail=20 app

# Verify backups completed
ls -lh /opt/backups/ | tail -5
```

### 8.2 Weekly Tasks
```bash
# Review security logs
docker-compose exec app grep "SECURITY\|WARNING" logs/audit.log

# Check disk usage
du -sh /opt/light-touch-errands/data/

# Review admin access attempts
docker-compose exec app grep "admin" logs/server.log
```

### 8.3 Monthly Tasks
```bash
# Update Docker images
docker-compose pull
docker-compose up -d

# Check for security updates
apt-get update
apt-get upgrade --dry-run

# Review SSL certificate expiry
certbot certificates

# Audit database integrity
docker-compose exec app sqlite3 data/bookings.db ".schema"
```

### 8.4 Update Application Code
```bash
# Pull latest changes
cd /opt/light-touch-errands
git pull origin main

# Rebuild if needed
docker-compose build

# Restart service
docker-compose restart

# Verify running
docker-compose logs app
```

---

## 9. TROUBLESHOOTING

### 9.1 Application Won't Start
```bash
# Check logs
docker-compose logs app

# Verify .env file
docker-compose exec app cat /app/.env | grep -v PASSWORD

# Check database
docker-compose exec app sqlite3 data/bookings.db ".tables"

# Rebuild
docker-compose build --no-cache
docker-compose up -d
```

### 9.2 Admin Access Denied
```bash
# Check IP whitelist
grep ADMIN_WHITELIST .env

# Check nginx logs
docker-compose logs nginx | grep "Access denied\|Forbidden"

# Test from server
curl -X GET -H "X-Real-IP: YOUR.IP" http://localhost:8002/admin

# Temporarily allow all (dev only)
# Edit .env: ADMIN_WHITELIST=*
# Restart: docker-compose restart
```

### 9.3 Database Issues
```bash
# Check database size
du -h /opt/light-touch-errands/data/bookings.db

# Verify database integrity
docker-compose exec app sqlite3 data/bookings.db "PRAGMA integrity_check;"

# View recent bookings
docker-compose exec app sqlite3 data/bookings.db "SELECT * FROM bookings LIMIT 5;"

# Restore from backup
docker-compose stop
cp /opt/backups/bookings_YYYYMMDD.db /opt/light-touch-errands/data/bookings.db
docker-compose start
```

### 9.4 SMTP/Email Issues
```bash
# Test SMTP connection
docker-compose exec app python3 << 'EOF'
import smtplib
import os
try:
    server = smtplib.SMTP(os.getenv('SMTP_HOST'), 587)
    server.starttls()
    server.login(os.getenv('SMTP_ADDRESS'), os.getenv('SMTP_PASSWORD'))
    print("✅ SMTP connection successful!")
    server.quit()
except Exception as e:
    print(f"❌ SMTP error: {e}")
EOF

# Check email logs
docker-compose exec app grep "email\|SMTP\|mail" logs/errors.log
```

---

## 10. RESTORE FROM DISASTER

### 10.1 Complete System Restore
```bash
# Stop services
docker-compose down

# Remove corrupted database
rm /opt/light-touch-errands/data/bookings.db

# Restore from backup
cp /opt/backups/bookings_YYYYMMDD.db /opt/light-touch-errands/data/bookings.db

# Restart
docker-compose up -d

# Verify
docker-compose logs app
```

### 10.2 Migrate to New VPS
```bash
# On old VPS - create full backup
tar -czf ~/full-backup.tar.gz /opt/light-touch-errands/

# Download
scp root@old.vps.ip:~/full-backup.tar.gz ./

# On new VPS - extract
tar -xzf full-backup.tar.gz -C /

# Reconfigure .env with new IP/domain
# Rebuild and start
cd /opt/light-touch-errands
docker-compose build
docker-compose up -d
```

---

## SECURITY CHECKLIST - BEFORE GO-LIVE

- [ ] Admin password is strong (20+ chars, mixed case, numbers, symbols)
- [ ] Admin password hash is correctly set in .env
- [ ] Admin IP whitelist contains ONLY client's IP
- [ ] SMTP credentials are correct (test email sent)
- [ ] Google Maps API key is active and restricted to domain
- [ ] SSL certificate installed and HTTPS working
- [ ] All environment variables are secret (not in git)
- [ ] Database backups are working and tested
- [ ] Firewall is configured properly
- [ ] Fail2Ban is active
- [ ] Logs are being generated
- [ ] Monitoring is set up (optional but recommended)
- [ ] Disaster recovery plan is documented

---

## SUPPORT & TROUBLESHOOTING

**Check documentation:**
- QUICK_START.md - Fast deployment guide
- DOCKER_DEPLOYMENT.md - Docker-specific setup
- nginx.conf - Nginx configuration notes
- backend.py - Application logic

**Common issues:**
1. Container won't start → Check logs: `docker-compose logs app`
2. Connection refused → Check firewall: `ufw status`
3. Database locked → Check running processes: `docker stats`
4. No emails sent → Check SMTP credentials and logs

---

**Deployment completed successfully! 🚀**

Monitor the application daily and perform backups regularly.
Contact Hostinger support if VPS-level issues occur.
