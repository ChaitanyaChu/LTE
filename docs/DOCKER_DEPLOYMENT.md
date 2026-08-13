# Docker Deployment Guide - Hostinger VPS

This is the easiest way to deploy Light Touch Errands on Hostinger. Everything runs in Docker containers with a single command.

## Prerequisites

- Hostinger VPS 2GB (or higher)
- Your domain name
- Docker and Docker Compose installed on VPS

## Step 1: Prepare Environment

### 1.1 SSH into Your VPS

```bash
ssh root@your-vps-ip-address
```

### 1.2 Install Docker and Docker Compose

```bash
# Update system
apt update && apt upgrade -y

# Install Docker
curl -fsSL https://get.docker.com -o get-docker.sh
sh get-docker.sh

# Install Docker Compose
curl -L "https://github.com/docker/compose/releases/latest/download/docker-compose-$(uname -s)-$(uname -m)" -o /usr/local/bin/docker-compose
chmod +x /usr/local/bin/docker-compose

# Verify installation
docker --version
docker-compose --version
```

## Step 2: Deploy Application

### 2.1 Clone Repository

```bash
cd /opt
git clone https://github.com/ChaitanyaChu/Light-Touch-Errands.git
cd Light-Touch-Errands
```

### 2.2 Configure Environment

```bash
# Copy environment template
cp .env.example .env

# Edit environment variables
nano .env
```

Fill in:
```
GMAIL_ADDRESS=your-email@gmail.com
GMAIL_PASSWORD=your-app-password
GOOGLE_MAPS_API_KEY=your-api-key
ADMIN_PASSWORD_HASH=your-sha256-hash
```

### 2.3 Start Docker Containers

```bash
docker-compose up -d
```

That's it! The application is now running.

## Step 3: Verify Deployment

### 3.1 Check Container Status

```bash
docker-compose ps
```

Should show all containers running:
- app (backend)
- nginx (web server)

### 3.2 Test Endpoints

```bash
# Frontend
curl http://localhost:8000

# Backend health
curl http://localhost:8001/health

# Admin dashboard
curl http://localhost:8002
```

## Step 4: Setup Domain

### 4.1 Update DNS Records

Point your domain to the VPS IP address:
- A record: your-domain.com -> VPS-IP
- CNAME: www.your-domain.com -> your-domain.com

### 4.2 Configure Nginx for Domain

Edit nginx.conf to replace placeholder domain:

```bash
nano nginx.conf
```

Uncomment and update the HTTPS section with your domain.

### 4.3 Setup SSL Certificate (Let's Encrypt)

```bash
# Install Certbot
apt install certbot python3-certbot-nginx -y

# Generate certificate
certbot certonly --standalone -d your-domain.com -d www.your-domain.com

# Copy certificates to ssl directory
mkdir -p ssl
cp /etc/letsencrypt/live/your-domain.com/fullchain.pem ssl/cert.pem
cp /etc/letsencrypt/live/your-domain.com/privkey.pem ssl/key.pem

# Fix permissions
chmod 644 ssl/cert.pem
chmod 600 ssl/key.pem
```

### 4.4 Restart Nginx

```bash
docker-compose restart nginx
```

## Step 5: Verify Live Site

```bash
# Test HTTPS
curl https://your-domain.com

# Check certificate
openssl s_client -connect your-domain.com:443
```

## Management Commands

### View Logs

```bash
# All container logs
docker-compose logs -f

# Backend logs only
docker-compose logs -f app

# Nginx logs
docker-compose logs -f nginx
```

### Stop Application

```bash
docker-compose down
```

### Restart Application

```bash
docker-compose restart
```

### Update Application

```bash
cd /opt/Light-Touch-Errands
git pull
docker-compose up -d --build
```

### Access Application Files

```bash
# Database backups
cd /opt/Light-Touch-Errands/data
ls -la

# Logs
cd /opt/Light-Touch-Errands/logs
tail -f audit.log
tail -f errors.log
```

## Backup Strategy

### 4.1 Automated Daily Backups

Create backup script `/opt/backup.sh`:

```bash
#!/bin/bash
BACKUP_DIR="/backups/light-touch-errands"
APP_DIR="/opt/Light-Touch-Errands"
DATE=$(date +%Y%m%d_%H%M%S)

mkdir -p $BACKUP_DIR

# Backup database
cp $APP_DIR/data/bookings.db $BACKUP_DIR/bookings.db.$DATE

# Backup config
cp $APP_DIR/config.json $BACKUP_DIR/config.json.$DATE

# Backup logs
tar -czf $BACKUP_DIR/logs.$DATE.tar.gz $APP_DIR/logs/

# Keep only last 30 days
find $BACKUP_DIR -type f -mtime +30 -delete

echo "Backup completed: $DATE"
```

### 4.2 Schedule Backup

```bash
# Add to crontab
crontab -e

# Add line:
0 2 * * * /opt/backup.sh
```

This runs backup daily at 2 AM.

## Monitoring

### Setup Basic Monitoring

```bash
# Check container health
docker-compose ps

# Monitor resources
docker stats

# Check disk space
df -h

# Check logs for errors
docker-compose logs | grep -i error
```

### Setup Alert Email

Add to crontab for daily health check:

```bash
0 9 * * * docker-compose -f /opt/Light-Touch-Errands/docker-compose.yml ps | grep -q healthy || echo "Application unhealthy" | mail -s "Alert: Light Touch Errands" admin@example.com
```

## Troubleshooting

### Container Won't Start

```bash
# Check logs
docker-compose logs app

# Verify environment
cat .env

# Verify file permissions
ls -la data/ logs/
```

### Port Already in Use

```bash
# Find process using port
lsof -i :8000
lsof -i :8001
lsof -i :8002

# Kill process (if needed)
kill -9 <PID>
```

### Database Connection Issues

```bash
# Check database file exists
ls -la data/bookings.db

# Check permissions
chmod 644 data/bookings.db
chmod 755 data/
```

### Nginx Not Proxying

```bash
# Test nginx config
docker-compose exec nginx nginx -t

# Restart nginx
docker-compose restart nginx

# Check nginx logs
docker-compose logs nginx
```

## Security Checklist

- [ ] SSH key authentication configured (disable password login)
- [ ] Firewall configured (UFW)
- [ ] SSL certificate installed
- [ ] Automated backups running
- [ ] Log rotation configured
- [ ] Admin password changed from default
- [ ] Environment variables secured
- [ ] Regular security updates

## Performance Optimization

### Monitor Container Performance

```bash
docker stats --no-stream
```

### Increase Resources (if needed)

Edit `docker-compose.yml`:

```yaml
services:
  app:
    # Add memory limit
    deploy:
      resources:
        limits:
          memory: 1G
        reservations:
          memory: 512M
```

### Enable Gzip Compression

Already configured in nginx.conf - reduces bandwidth by 70%.

## Support

For issues:
1. Check logs: `docker-compose logs`
2. Verify environment: `cat .env`
3. Test connectivity: `curl http://localhost:8000`
4. Review documentation in docs/ directory

## Summary

**Total deployment time: 10-15 minutes**

One command to deploy:
```bash
docker-compose up -d
```

One command to update:
```bash
docker-compose up -d --build
```

Everything runs in isolated containers with automatic restart.
