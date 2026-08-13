# 🚀 Hostinger VPS Deployment Guide

## Overview

Once deployed on Hostinger, your booking system will be accessible to customers via a professional URL like:
- **Customer Portal**: `https://lighttoucherrands.com`
- **Admin Dashboard**: `https://lighttoucherrands.com/admin` or separate subdomain

---

## 📋 Prerequisites

✅ Hostinger VPS account (Python 3.9+ support)
✅ Domain name (e.g., lighttoucherrands.com)
✅ SSH access to your VPS
✅ Basic Linux command knowledge

---

## 🔧 Step-by-Step Deployment

### Step 1: Set Up Your Domain

**On Hostinger Dashboard:**
1. Go to **Domains** → Your domain
2. Point nameservers to Hostinger's nameservers (usually pre-configured)
3. In **DNS Settings**, create an A record:
   - Type: `A`
   - Name: `@` (root domain)
   - Value: Your VPS IP address
4. (Optional) For admin subdomain:
   - Type: `A`
   - Name: `admin`
   - Value: Your VPS IP address

**Wait 15-30 minutes for DNS propagation**

### Step 2: Connect to Your VPS via SSH

```bash
# SSH into your VPS (replace with your IP)
ssh root@YOUR_VPS_IP

# Update system packages
sudo apt update && sudo apt upgrade -y

# Install required packages
sudo apt install -y python3.9 python3.9-venv python3-pip nginx git curl
```

### Step 3: Clone Your Project

```bash
# Navigate to web root
cd /var/www

# Clone your repository (or upload your files)
git clone https://github.com/yourusername/light-touch-errands.git
cd light-touch-errands

# Create Python virtual environment
python3.9 -m venv venv
source venv/bin/activate

# Install Python dependencies
pip install pydantic cryptography email-validator

# Create data directory
mkdir -p data
chmod 700 data
```

### Step 4: Create .env File

```bash
# On your VPS, create and edit .env
nano .env
```

Add the following (update with your actual values):

```
# Google Maps API
GOOGLE_MAPS_API_KEY=your_api_key_here

# Email Configuration (Gmail)
GAYLEEN_EMAIL=gayleen@lighttoucherrands.com
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your_gmail@gmail.com
SMTP_PASSWORD=your_gmail_app_password

# Server Configuration
HOST=127.0.0.1
PORT=8001
ADMIN_PORT=8002
ALLOWED_ORIGIN=https://lighttoucherrands.com
```

Save: `Ctrl+O` → Enter → `Ctrl+X`

### Step 5: Set Up Nginx Reverse Proxy

Create Nginx configuration:

```bash
sudo nano /etc/nginx/sites-available/lighttoucherrands
```

Add this configuration:

```nginx
# Redirect HTTP to HTTPS
server {
    listen 80;
    listen [::]:80;
    server_name lighttoucherrands.com www.lighttoucherrands.com;
    return 301 https://$server_name$request_uri;
}

# HTTPS - Frontend & API
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name lighttoucherrands.com www.lighttoucherrands.com;

    # SSL certificates (we'll set these up next)
    ssl_certificate /etc/letsencrypt/live/lighttoucherrands.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/lighttoucherrands.com/privkey.pem;

    # Security headers
    add_header Strict-Transport-Security "max-age=31536000; includeSubDomains" always;
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-Content-Type-Options "nosniff" always;

    # Serve static frontend files
    location / {
        root /var/www/light-touch-errands;
        try_files $uri $uri/ /index.html;
        expires 1d;
        add_header Cache-Control "public, immutable";
    }

    # Backend API proxy
    location /book {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location /suggest {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /geocode {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }

    location /get-config {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
    }

    location /toggle-bookings {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
    }

    location /update-booking-status {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
    }

    location /get-booked-times {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
    }

    location /upload-file {
        proxy_pass http://127.0.0.1:8001;
        proxy_set_header Host $host;
        proxy_request_buffering off;
        proxy_buffering off;
    }
}

# Admin Dashboard (separate port/subdomain)
server {
    listen 443 ssl http2;
    listen [::]:443 ssl http2;
    server_name admin.lighttoucherrands.com;

    ssl_certificate /etc/letsencrypt/live/lighttoucherrands.com/fullchain.pem;
    ssl_certificate_key /etc/letsencrypt/live/lighttoucherrands.com/privkey.pem;

    add_header Strict-Transport-Security "max-age=31536000" always;

    location / {
        proxy_pass http://127.0.0.1:8002;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

Enable the site:

```bash
sudo ln -s /etc/nginx/sites-available/lighttoucherrands /etc/nginx/sites-enabled/
sudo nginx -t  # Test configuration
sudo systemctl restart nginx
```

### Step 6: Set Up SSL/HTTPS (Let's Encrypt)

```bash
# Install Certbot
sudo apt install -y certbot python3-certbot-nginx

# Get SSL certificate (automatic renewal)
sudo certbot certonly --nginx -d lighttoucherrands.com -d www.lighttoucherrands.com -d admin.lighttoucherrands.com

# Verify renewal (should show success)
sudo certbot renew --dry-run
```

### Step 7: Create Systemd Services

**Frontend/Static Files Service:**

```bash
sudo nano /etc/systemd/system/light-touch-frontend.service
```

```ini
[Unit]
Description=Light Touch Errands Frontend (Nginx)
After=network.target

[Service]
Type=simple
Restart=always
RestartSec=5
ExecStart=/usr/sbin/nginx -g "daemon off;"
ExecReload=/bin/kill -HUP $MAINPID
ExecStop=/bin/kill -TERM $MAINPID
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

**Backend API Service:**

```bash
sudo nano /etc/systemd/system/light-touch-backend.service
```

```ini
[Unit]
Description=Light Touch Errands Backend API
After=network.target
Wants=light-touch-frontend.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/light-touch-errands
Environment="PATH=/var/www/light-touch-errands/venv/bin"
ExecStart=/var/www/light-touch-errands/venv/bin/python3.9 backend.py
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

**Admin Dashboard Service:**

```bash
sudo nano /etc/systemd/system/light-touch-admin.service
```

```ini
[Unit]
Description=Light Touch Errands Admin Dashboard
After=network.target
Wants=light-touch-backend.service

[Service]
Type=simple
User=www-data
WorkingDirectory=/var/www/light-touch-errands
Environment="PATH=/var/www/light-touch-errands/venv/bin"
ExecStart=/var/www/light-touch-errands/venv/bin/python3.9 admin.py
Restart=always
RestartSec=5
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

Enable and start services:

```bash
sudo systemctl daemon-reload
sudo systemctl enable light-touch-frontend.service
sudo systemctl enable light-touch-backend.service
sudo systemctl enable light-touch-admin.service
sudo systemctl start light-touch-frontend.service
sudo systemctl start light-touch-backend.service
sudo systemctl start light-touch-admin.service

# Check status
sudo systemctl status light-touch-backend.service
sudo systemctl status light-touch-admin.service
```

### Step 8: Set File Permissions

```bash
# Set proper permissions for www-data user
sudo chown -R www-data:www-data /var/www/light-touch-errands
sudo chmod -R 755 /var/www/light-touch-errands
sudo chmod 700 /var/www/light-touch-errands/data

# Make sure config files are readable
sudo chmod 644 /var/www/light-touch-errands/.env
sudo chmod 644 /var/www/light-touch-errands/config.json
```

### Step 9: Set Up Automated Backups

Create backup script:

```bash
sudo nano /usr/local/bin/backup-light-touch.sh
```

```bash
#!/bin/bash
BACKUP_DIR="/backups/light-touch-errands"
DATE=$(date +%Y%m%d_%H%M%S)
mkdir -p $BACKUP_DIR

# Backup database
cp /var/www/light-touch-errands/data/bookings.db $BACKUP_DIR/bookings_$DATE.db

# Backup config
cp /var/www/light-touch-errands/config.json $BACKUP_DIR/config_$DATE.json

# Backup uploaded files
cp -r /var/www/light-touch-errands/data/uploads $BACKUP_DIR/uploads_$DATE/

# Keep only last 30 days
find $BACKUP_DIR -type f -mtime +30 -delete

echo "Backup completed: $DATE"
```

Make executable and schedule:

```bash
sudo chmod +x /usr/local/bin/backup-light-touch.sh

# Add to crontab (daily backup at 2 AM)
sudo crontab -e
# Add this line:
# 0 2 * * * /usr/local/bin/backup-light-touch.sh
```

---

## 🌐 Accessing Your Application

### **For Customers:**
```
https://lighttoucherrands.com
```

Features available:
- Browse services
- View FAQ and policies
- Submit booking requests
- Upload payment proof
- Get instant confirmation

### **For Gayleen (Admin):**
```
https://admin.lighttoucherrands.com
```
or
```
https://lighttoucherrands.com/admin
```

Features available:
- View all bookings
- Update booking status
- Enable/disable booking form
- Set maintenance messages
- View booking statistics

### **Backend API (For Testing):**
```
https://lighttoucherrands.com/get-config
```

---

## ✅ Post-Deployment Checklist

- [ ] DNS pointing to VPS IP
- [ ] SSL certificate installed and auto-renewing
- [ ] Nginx reverse proxy configured
- [ ] Backend service running (`sudo systemctl status light-touch-backend`)
- [ ] Admin service running (`sudo systemctl status light-touch-admin`)
- [ ] .env file with correct credentials
- [ ] Test booking submission
- [ ] Verify email notifications arrive
- [ ] Test admin dashboard login
- [ ] Test booking form disable/enable
- [ ] Check database encryption working
- [ ] Backups scheduled

---

## 🔍 Monitoring & Troubleshooting

### Check Service Status
```bash
sudo systemctl status light-touch-backend.service
sudo systemctl status light-touch-admin.service
sudo systemctl status nginx
```

### View Logs
```bash
# Backend logs
sudo journalctl -u light-touch-backend.service -f

# Admin logs
sudo journalctl -u light-touch-admin.service -f

# Nginx logs
sudo tail -f /var/log/nginx/error.log
```

### Restart Services
```bash
sudo systemctl restart light-touch-backend.service
sudo systemctl restart light-touch-admin.service
sudo systemctl restart nginx
```

### Test API Endpoints
```bash
# From your VPS or any machine
curl https://lighttoucherrands.com/get-config
curl https://lighttoucherrands.com/health
```

---

## 📊 Monitoring

### System Resources
```bash
# CPU and memory usage
htop

# Disk usage
df -h

# Process memory
ps aux | grep python
```

### Application Health
```bash
# Backend process check
ps aux | grep 'backend.py'

# Admin process check
ps aux | grep 'admin.py'

# Port listening check
sudo netstat -tlnp | grep python
```

---

## 🆘 Common Issues & Solutions

### Issue: Backend not starting
```bash
# Check logs
sudo journalctl -u light-touch-backend.service -n 20

# Verify .env file exists
ls -la /var/www/light-touch-errands/.env

# Test Python directly
cd /var/www/light-touch-errands
./venv/bin/python3.9 backend.py
```

### Issue: Nginx 502 Bad Gateway
```bash
# Verify backend is running
sudo systemctl status light-touch-backend.service

# Check if backend is listening on port 8001
sudo netstat -tlnp | grep 8001

# Test backend connectivity
curl http://127.0.0.1:8001/health
```

### Issue: SSL certificate not renewing
```bash
# Check cert status
sudo certbot certificates

# Renew manually
sudo certbot renew --force-renewal

# Restart nginx
sudo systemctl restart nginx
```

### Issue: Database locked
```bash
# Restart backend service
sudo systemctl restart light-touch-backend.service

# Check database file
ls -la /var/www/light-touch-errands/data/bookings.db
```

---

## 📞 Customer Communication

### Email to Customers (After Going Live)

Subject: **Light Touch Errands Booking Portal is Now Live!**

```
Dear Valued Customers,

We're excited to announce that our new online booking system is now live!

🌐 Visit our website: https://lighttoucherrands.com

You can now:
✅ Browse all our services
✅ Check availability and book online
✅ Submit payment proof instantly
✅ Get instant booking confirmation

For questions or to book over the phone, contact us directly.

Best regards,
Gayleen
Light Touch Errands
📞 [Your Phone]
📧 [Your Email]
```

---

## 🚀 Performance Tips

1. **Enable Gzip Compression** (in Nginx):
   ```nginx
   gzip on;
   gzip_types text/plain text/css application/json;
   gzip_min_length 1000;
   ```

2. **Set Up CloudFlare** (optional):
   - Free CDN for faster content delivery
   - DDoS protection
   - Analytics

3. **Monitor Database Size**:
   ```bash
   du -sh /var/www/light-touch-errands/data/bookings.db
   ```

4. **Monitor Disk Space**:
   ```bash
   df -h /var/www
   ```

---

## 📋 Important Files Checklist

Ensure these files exist on your VPS:
- ✅ `.env` - Environment variables
- ✅ `config.json` - Booking control settings
- ✅ `backend.py` - API server
- ✅ `admin.py` - Admin dashboard
- ✅ `database.py` - Database module
- ✅ `file_handler.py` - File upload security
- ✅ `js/app.js` - Frontend JavaScript
- ✅ `css/styles.css` - Frontend styles
- ✅ `index.html` - Frontend HTML
- ✅ `data/.encryption_key` - Database encryption key (auto-created)
- ✅ `data/bookings.db` - SQLite database (auto-created)

---

## 💰 Hostinger VPS Costs

**Typical Setup:**
- VPS Plan: ~$10-15/month (Python 3.9+)
- Domain: ~$10/year
- **Total Annual**: ~$130-185

**What's Included:**
- Unlimited bandwidth
- SSL certificate (free Let's Encrypt)
- 24/7 support
- Automated backups (optional)
- Full root access

---

## ✨ What Your Customers See

### Homepage
```
Light Touch Errands Website
├── Navigation (Services, About, FAQ)
├── Hero Section
├── "Book Now" Button
└── Footer with contact info

URL: https://lighttoucherrands.com
```

### Booking Page
```
BOOK YOUR SERVICE

✅ Select Service
✅ Enter Date & Time
✅ Enter Location Details
✅ Enter Your Info
✅ Upload Payment Proof
✅ Submit

Confirmation: "Thank you for your booking!"

URL: https://lighttoucherrands.com#booking
```

### Admin Dashboard
```
Booking Management
├── Statistics (Total, Pending, Confirmed)
├── Bookings Table
├── Status Updates
├── System Controls
│   ├── Enable/Disable Bookings
│   └── Maintenance Messages
└── Logout

URL: https://admin.lighttoucherrands.com
Password: [Your secure password]
```

---

## 🎓 Learning Resources

- Hostinger SSH/Linux: https://support.hostinger.com/
- Nginx Docs: https://nginx.org/en/docs/
- Let's Encrypt: https://letsencrypt.org/docs/
- Systemd Services: https://wiki.ubuntu.com/systemd

---

## ✅ Final Steps

1. **Deploy on Hostinger VPS** (following steps above)
2. **Test all functionality** on live domain
3. **Announce to customers** with booking URL
4. **Monitor first week** for any issues
5. **Set up backups** and monitoring
6. **Enjoy automated bookings!** 🎉

---

Need help? Check logs, test connectivity, and verify .env configuration!
