# Light Touch Errands - Booking Platform

Professional, secure, and search-optimized online booking system for personal errand services.

## Overview

Light Touch Errands is a complete booking platform for service businesses, featuring a customer-facing website with real-time booking capabilities and a password-protected admin dashboard for managing appointments and operations.

## Features

### Customer-Facing Platform
- Service selection (6 service categories)
- Date and time slot availability checking
- Location autocomplete with Google Maps integration
- Secure payment proof file uploads
- Form validation (email, phone, required fields)
- Mobile-responsive design
- Real-time availability updates

### Admin Dashboard
- Real-time booking management
- Booking status tracking (Pending, Confirmed, Completed, Cancelled)
- Interactive analytics charts
- System controls (enable/disable bookings, maintenance messages)
- Booking statistics and metrics
- Audit trail of all administrative actions

### Security
- Password-protected admin access
- AES-128 Fernet encryption for sensitive data
- SHA-256 password hashing
- Rate limiting (configurable per endpoint)
- File upload validation using magic bytes
- Input validation using Pydantic
- CORS configuration for cross-origin requests
- Audit logging with IP tracking and timestamps

### Infrastructure
- Python Flask backend API
- SQLite database with encryption
- HTTPS/SSL ready
- Systemd service management
- Nginx reverse proxy support
- Automated daily backups
- Comprehensive logging

## Quick Start

### Prerequisites
- Python 3.8+
- Gmail account with app password
- Google Maps API key

### Installation

```bash
# Clone repository
git clone https://github.com/ChaitanyaChu/Light-Touch-Errands.git
cd Light-Touch-Errands

# Create virtual environment
python3 -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install pydantic cryptography requests
```

### Configuration

Create `.env` file in project root:
```
GMAIL_ADDRESS=your-email@gmail.com
GMAIL_PASSWORD=your-app-password
GOOGLE_MAPS_API_KEY=your-api-key
ADMIN_PASSWORD_HASH=your-sha256-hash
TEST_MODE=false
```

Generate admin password hash:
```bash
python3 -c "import hashlib; print(hashlib.sha256(b'your_password').hexdigest())"
```

### Running the Application

```bash
# Terminal 1: Frontend server (port 8000)
python3 -m http.server 8000

# Terminal 2: Backend API server (port 8001)
python3 backend.py

# Browser: Admin dashboard (port 8002)
# Navigate to http://localhost:8002
```

## Project Structure

```
Light-Touch-Errands/
├── README.md
├── PROJECT_SUMMARY.md
├── IMPLEMENTATION_COMPLETE.md
├── VERIFICATION_CHECKLIST.md
├── robots.txt
├── sitemap.xml
├── .gitignore
│
├── backend.py              Python Flask API server
├── admin.py                Admin dashboard HTML generator
├── database.py             SQLite operations with encryption
├── file_handler.py         Secure file upload handling
├── audit_log.py            Security audit logging system
├── index.html              Main website and booking form
├── config.json             Runtime configuration
│
├── css/
│   └── styles.css          Main website styling (DM Sans font)
│
├── js/
│   └── app.js              Client-side booking logic
│
├── docs/
│   ├── SEO_OPTIMIZATION_GUIDE.md
│   ├── HOSTINGER_DEPLOYMENT_GUIDE.md
│   ├── SECURE_SETUP.md
│   ├── CUSTOMER_ACCESS_GUIDE.md
│   ├── BOOKING_CONTROL_FEATURE.md
│   ├── EMAIL_SETUP.md
│   ├── FILE_UPLOAD_SECURITY.md
│   └── (11 additional guides)
│
├── data/
│   ├── bookings.db
│   └── .admin_password
│
├── logs/
│   ├── server.log
│   ├── errors.log
│   ├── audit.log
│   └── audit.json
│
└── tests/
    ├── load_test.py
    ├── detailed_error_test.py
    └── archive_admin_old.py
```

## API Endpoints

### Public Endpoints
- `GET /` - Homepage
- `GET /admin` - Admin dashboard
- `POST /book` - Submit booking
- `GET /get-config` - Get system configuration
- `GET /admin-stats` - Get dashboard statistics
- `GET /get-booked-times` - Check availability for date

### Admin Endpoints (Password Protected)
- `POST /toggle-bookings` - Enable/disable booking form
- `POST /update-maintenance-message` - Set maintenance notice
- `POST /update-booking-status` - Change booking status

### Support Endpoints
- `POST /suggest` - Google Places autocomplete
- `POST /geocode` - Google Maps geocoding
- `POST /upload-file` - Handle file uploads

## Security Features

### Authentication
- Admin password with SHA-256 hashing
- Session-based access control
- Unauthorized access logging

### Data Protection
- AES-128 Fernet encryption for sensitive fields
- Secure SQLite database
- HTTPS/SSL support for production
- Secure file upload validation

### Rate Limiting
- 20 requests/minute for booking endpoint
- 50 requests/minute for suggestion and geocoding
- IP-based rate limiting to prevent abuse

### Audit Logging
- All admin actions logged with timestamps
- IP address tracking
- Machine-readable JSON format
- Human-readable text format
- Searchable and analyzable logs

## Search Engine Optimization

- XML sitemap for all pages
- Robots.txt with crawler directives
- Meta tags (title, description, Open Graph, Twitter)
- Schema markup (Organization, LocalBusiness, FAQPage, Service)
- Mobile-first responsive design
- Core Web Vitals optimization
- WCAG AA accessibility compliance

## Testing

### Load Testing
```bash
cd tests
python3 load_test.py
```

Tests concurrent requests, rate limiting, and performance under load.

### Manual Testing
API testing examples provided in documentation. Test procedures include:
- Booking submission and validation
- File upload and magic byte verification
- Rate limiting enforcement
- Admin operations and authentication

## Deployment

### Local Development
Use the quick start section above.

### Production Deployment
See `docs/HOSTINGER_DEPLOYMENT_GUIDE.md` for complete VPS setup including:
- Server provisioning and security hardening
- Nginx reverse proxy configuration
- SSL/TLS with Let's Encrypt
- Systemd service setup
- Automated backups
- Monitoring and troubleshooting

### Recommended Hostinger Plan
- VPS 2GB for startup/low-traffic phase
- Scalable to larger plans as traffic grows
- Unmetered bandwidth
- Daily automated backups

## Configuration Files

### Environment Variables (.env)
```
GMAIL_ADDRESS=business-email@gmail.com
GMAIL_PASSWORD=app-specific-password
GOOGLE_MAPS_API_KEY=your-api-key
ADMIN_PASSWORD_HASH=sha256-hash
TEST_MODE=false
```

### Runtime Configuration (config.json)
```json
{
  "bookings_enabled": true,
  "maintenance_message": "Optional message for customers"
}
```

## Logging

### Log Files Location
- `logs/server.log` - Server operations and info level events
- `logs/errors.log` - Error level events only
- `logs/audit.log` - Human-readable audit trail
- `logs/audit.json` - Machine-readable audit trail

### Audit Events
- Admin login attempts (success/failure)
- Booking creation
- Booking status changes
- Configuration updates
- Unauthorized access attempts
- System errors

## Monitoring and Maintenance

### Daily Tasks
- Monitor error logs for issues
- Review audit logs for unauthorized access attempts
- Check database size and performance

### Weekly Tasks
- Verify backups are running
- Monitor server resource usage
- Check rate limiting statistics

### Monthly Tasks
- Review audit logs for patterns
- Update maintenance if needed
- Test backup restoration

## Performance Metrics

- Response time: <500ms for 95th percentile
- Database queries: <100ms for typical operations
- Core Web Vitals:
  - Largest Contentful Paint: <2.5s
  - Interaction to Next Paint: <200ms
  - Cumulative Layout Shift: <0.1

## Troubleshooting

### Bookings Not Saving
1. Verify database file exists: `ls -l data/bookings.db`
2. Check encryption keys in database.py
3. Review error logs: `tail -f logs/errors.log`

### Admin Login Issues
1. Verify password hash in data/.admin_password
2. Check CORS settings for admin port
3. Clear browser cache

### Email Not Sending
1. Verify Gmail app password (not account password)
2. Check SMTP settings in backend.py
3. Review logs: `grep "email" logs/server.log`

### Time Slots Not Updating
1. Verify date format (mm/dd/yyyy)
2. Check backend query for booked times
3. Confirm database has booking records

## Technical Stack

- **Backend**: Python 3.8+, Flask-like HTTP server
- **Database**: SQLite with Fernet encryption
- **Frontend**: HTML5, CSS3 (DM Sans font), Vanilla JavaScript
- **Encryption**: AES-128 Fernet for sensitive data
- **Hashing**: SHA-256 for passwords
- **APIs**: Google Maps, Google Places
- **Email**: Gmail SMTP
- **Server**: Nginx reverse proxy, Systemd services
- **SSL/TLS**: Let's Encrypt

## Support & Documentation

For detailed guides and troubleshooting:
- `docs/HOSTINGER_DEPLOYMENT_GUIDE.md` - Production deployment
- `docs/SECURE_SETUP.md` - Security configuration
- `docs/EMAIL_SETUP.md` - Email configuration
- `docs/SEO_OPTIMIZATION_GUIDE.md` - Search engine optimization
- `docs/CUSTOMER_ACCESS_GUIDE.md` - Customer experience guide

## Performance Requirements

Recommended hosting for startup phase:
- Hostinger VPS 2GB: $10-12/month
- 1 vCPU, 2GB RAM, 40GB SSD
- Scales to 4GB+ as traffic grows

Estimated resource usage:
- OS and base services: 300-400 MB
- Python backend: 150-200 MB
- SQLite database: 50-100 MB
- Logs and temporary files: 200-300 MB

## License

Private project for Light Touch Errands business use only.

## Getting Started with Production

1. Review and complete the deployment guide
2. Configure environment variables for production
3. Set up automated backups
4. Configure monitoring and alerts
5. Test recovery procedures
6. Monitor audit logs regularly

For questions or issues, refer to the documentation in the docs/ directory or review the audit logs for error details.

---

**Version**: 2.0  
**Last Updated**: August 12, 2026  
**Status**: Production Ready
