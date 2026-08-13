# Quick Start - Deploy on Hostinger in 15 Minutes

## Pre-Deployment Checklist

Before you start, gather these:
- [ ] Hostinger VPS IP address
- [ ] SSH credentials (username: root or your user)
- [ ] Your domain name (optional, can be added later)
- [ ] Gmail app password (from Google Account settings)
- [ ] Google Maps API key
- [ ] Admin password you want to use

## Deployment Steps

### Step 1: SSH into Your VPS (2 minutes)

```bash
ssh root@YOUR_VPS_IP
```

When prompted, enter your password.

### Step 2: Install Docker (3 minutes)

```bash
curl -fsSL https://get.docker.com -o get-docker.sh && sh get-docker.sh
```

Verify it worked:
```bash
docker --version
```

### Step 3: Upload Application (2 minutes)

From your local machine (not in the VPS), open a new terminal and run:

```bash
scp -r "Light Touch Errands" root@YOUR_VPS_IP:/opt/
```

This uploads your entire project.

### Step 4: Configure Environment (2 minutes)

Back in your VPS terminal:

```bash
cd /opt/Light\ Touch\ Errands
cp .env.example .env
nano .env
```

Edit the `.env` file with your values:
```
GMAIL_ADDRESS=your-email@gmail.com
GMAIL_PASSWORD=your-app-password
GOOGLE_MAPS_API_KEY=your-api-key
ADMIN_PASSWORD_HASH=sha256-hash-of-your-password
```

To generate the admin password hash:
```bash
echo -n "your-password" | sha256sum
```

Press `Ctrl+X` then `Y` to save in nano.

### Step 5: Start Application (1 minute)

```bash
docker-compose up -d
```

That's it! Your application is now running.

### Step 6: Verify (2 minutes)

```bash
# Check containers are running
docker-compose ps

# Test frontend
curl http://localhost:8000

# Test backend
curl http://localhost:8001/health

# Test admin dashboard
curl http://localhost:8002
```

## Post-Deployment: Setup Domain (Optional)

### Add Domain Name

1. Update your domain's DNS A record to point to your VPS IP
2. Wait 24 hours for DNS to propagate
3. Edit `nginx.conf` and uncomment the HTTPS section
4. Install SSL certificate:

```bash
apt install certbot -y
certbot certonly --standalone -d your-domain.com
mkdir -p ssl
cp /etc/letsencrypt/live/your-domain.com/fullchain.pem ssl/cert.pem
cp /etc/letsencrypt/live/your-domain.com/privkey.pem ssl/key.pem
docker-compose restart nginx
```

Visit `https://your-domain.com` in your browser.

## Daily Operations

### View Logs
```bash
docker-compose logs -f
```

### Restart Application
```bash
docker-compose restart
```

### Stop Application
```bash
docker-compose down
```

### Update Application

When you make changes locally:

```bash
# On your local machine
cd "Light Touch Errands"
git add .
git commit -m "your changes"
git push

# On VPS
cd /opt/Light\ Touch\ Errands
git pull
docker-compose up -d --build
```

## Backup Your Data

### Manual Backup
```bash
# Backup database
cp /opt/Light\ Touch\ Errands/data/bookings.db ~/bookings.db.backup

# Backup config
cp /opt/Light\ Touch\ Errands/config.json ~/config.json.backup
```

### Automated Daily Backup

Create file `/opt/backup.sh`:

```bash
#!/bin/bash
BACKUP_DIR="/backups"
mkdir -p $BACKUP_DIR
DATE=$(date +%Y%m%d_%H%M%S)

cp /opt/Light\ Touch\ Errands/data/bookings.db $BACKUP_DIR/bookings.db.$DATE
cp /opt/Light\ Touch\ Errands/config.json $BACKUP_DIR/config.json.$DATE

# Keep only last 30 days
find $BACKUP_DIR -type f -mtime +30 -delete

echo "Backup completed: $DATE"
```

Make it executable:
```bash
chmod +x /opt/backup.sh
```

Add to crontab for daily 2 AM backups:
```bash
crontab -e
```

Add this line:
```
0 2 * * * /opt/backup.sh
```

## Troubleshooting

### Container won't start
```bash
docker-compose logs app
```

### Port already in use
```bash
# See what's using port 8000
lsof -i :8000

# Kill it if needed
kill -9 <PID>
```

### Can't connect to application
```bash
# Make sure Docker is running
docker ps

# Make sure containers are up
docker-compose ps

# Restart containers
docker-compose restart
```

### Database issues
```bash
# Check database file exists
ls -la /opt/Light\ Touch\ Errands/data/bookings.db

# Fix permissions if needed
chmod 644 /opt/Light\ Touch\ Errands/data/bookings.db
```

## Access Your Application

### Frontend (Booking Page)
```
http://YOUR_VPS_IP:8000
```

### Backend API
```
http://YOUR_VPS_IP:8001
```

### Admin Dashboard
```
http://YOUR_VPS_IP:8002
```

### With Domain (after setup)
```
https://your-domain.com
```

## Support

For detailed documentation, see `docs/DOCKER_DEPLOYMENT.md`

Common issues:
1. Application not responding → check `docker-compose logs`
2. Port conflicts → check with `lsof -i :PORT`
3. Database issues → verify file at `/opt/Light\ Touch\ Errands/data/bookings.db`
4. Environment variables → verify `.env` file has all required values

## Summary

You now have:
✅ Application running in Docker containers
✅ Nginx reverse proxy
✅ Automatic restart on failure
✅ Easy backup strategy
✅ Ready for domain setup

Your application is production-ready!
