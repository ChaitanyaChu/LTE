# Email Setup Guide - Light Touch Errands Booking System

This guide explains how to set up email notifications so Gayleen receives booking requests automatically.

## How It Works

1. Customer fills out booking form on website
2. Form submits to backend at `http://localhost:8001/book`
3. Backend validates the data
4. Backend sends formatted email to Gayleen's email address
5. Customer sees confirmation message
6. Email is logged in `logs/server.log` for tracking

---

## Setup Steps

### Step 1: Get Gmail App Password (Recommended)

Using your personal Gmail account is the easiest option.

**For Gmail accounts:**

1. Go to [Google Account Security](https://myaccount.google.com/security)
2. Enable **2-Factor Authentication** (if not already enabled)
3. Go back to Security → App passwords
4. Select "Mail" and "Windows Computer"
5. Google will generate a 16-character password
6. Copy this password (you'll need it in Step 2)

**Note:** If you don't see "App passwords" option, you need to enable 2-Factor Authentication first.

---

### Step 2: Set Environment Variables

Create a `.env` file in the Light Touch Errands project directory:

```bash
# Navigate to project directory
cd /Users/chay/Desktop/Light\ Touch\ Errands

# Create .env file
cat > .env << 'EOF'
# Email Configuration
GAYLEEN_EMAIL=gayleen@lighttoucherrands.com
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-gmail@gmail.com
SMTP_PASSWORD=your-16-char-app-password
SENDER_EMAIL=your-gmail@gmail.com

# API Configuration
GOOGLE_MAPS_API_KEY=your-existing-key
ALLOWED_ORIGIN=http://localhost:8000
HOST=127.0.0.1
PORT=8001
EOF
```

Replace these values:
- `GAYLEEN_EMAIL`: The email address that will RECEIVE booking notifications
- `SMTP_USERNAME`: Your Gmail address (the account that SENDS emails)
- `SMTP_PASSWORD`: The 16-character app password from Step 1
- `SENDER_EMAIL`: Usually same as SMTP_USERNAME

---

### Step 3: Load Environment Variables (Windows PowerShell)

```powershell
# On Windows PowerShell, load .env file
Get-Content .env | ForEach-Object {
    if ($_ -match '^([^=]+)=(.*)$') {
        [Environment]::SetEnvironmentVariable($matches[1], $matches[2])
    }
}
```

---

### Step 4: Load Environment Variables (Mac/Linux)

```bash
# On Mac/Linux, load .env file
export $(cat .env | grep -v '^#' | xargs)
```

Or add to your shell profile:

```bash
# Add to ~/.zshrc or ~/.bash_profile
source /Users/chay/Desktop/Light\ Touch\ Errands/.env
```

---

### Step 5: Start the Backend Server

```bash
cd /Users/chay/Desktop/Light\ Touch\ Errands
python3 backend.py
```

You should see:
```
============================================================
Princeton address server is running
API:      http://127.0.0.1:8001
Health:   http://127.0.0.1:8001/health
Frontend: http://localhost:8000
Logs:     logs
Rate Limits:
  - /suggest:  50 requests/minute
  - /geocode:  50 requests/minute
  - /book:     20 requests/minute
============================================================
```

---

### Step 6: Test Email Sending

#### Via curl (Command Line):

```bash
curl -X POST http://localhost:8001/book \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "email": "john@example.com",
    "phone": "(903) 555-1234",
    "service": "grocery",
    "pickup_address": "123 Main St, Princeton, TX 75407",
    "dropoff_address": "456 Oak St, Princeton, TX 75407",
    "date_time": "2026-08-10 10:00 AM",
    "special_instructions": "Use fragile items box"
  }'
```

Expected response:
```json
{
  "success": true,
  "message": "Booking submitted successfully. Gayleen will contact you shortly to confirm."
}
```

#### Via the Website:

1. Go to http://localhost:8000
2. Click "Book Now"
3. Fill out the form
4. Submit

You should see: "Booking submitted successfully. Gayleen will contact you shortly to confirm."

---

## Email Logs

All email activity is logged in two files:

```bash
# View all server activity
tail -f logs/server.log

# View errors only
tail -f logs/errors.log

# Search for booking emails
grep "Booking" logs/server.log

# Search for email failures
grep "email" logs/errors.log
```

---

## Troubleshooting

### "Email credentials not configured"
- Check that `.env` file exists in the project directory
- Verify environment variables are loaded: `echo $SMTP_USERNAME`
- Make sure backend is restarted after loading .env

### "SMTP authentication failed"
- Verify Gmail app password is correct (not your regular password)
- Check that 2-Factor Authentication is enabled
- Try generating a new app password

### "Email not received"
- Check spam/junk folder
- Verify GAYLEEN_EMAIL is correct
- Check logs for errors: `tail -f logs/errors.log`
- Make sure Gmail allows "Less secure apps" (if using regular password instead of app password)

### "Connection refused" or "Cannot connect to SMTP"
- Ensure internet connection is working
- Verify SMTP_SERVER is "smtp.gmail.com"
- Verify SMTP_PORT is "587"
- Check firewall isn't blocking port 587

### Backend won't start
- Run: `python3 -m py_compile backend.py`
- Check for syntax errors in the output
- Verify all imports are available

---

## Email Content Example

When a booking is submitted, Gayleen receives an email like:

```
Subject: New Booking Request: John Doe

New Booking Request from Light Touch Errands Website

Customer Information:
- Name: John Doe
- Email: john@example.com
- Phone: (903) 555-1234

Service Details:
- Service Type: Grocery & Retail Pickups
- Pickup Address: 123 Main St, Princeton, TX 75407
- Dropoff Address: 456 Oak St, Princeton, TX 75407
- Requested Date/Time: 2026-08-10 10:00 AM

Special Instructions:
Use fragile items box

---
This is an automated notification from your Light Touch Errands booking system.
Please contact the customer at john@example.com or (903) 555-1234 to confirm the booking.
```

---

## Security Notes

✅ **Email credentials are secured:**
- Stored in `.env` file (not in code)
- Never exposed to frontend
- Never logged in plain text
- Only used on backend for outgoing mail

✅ **Booking data is protected:**
- Validated on backend
- Email is rate-limited (20 requests/minute per IP)
- Errors don't expose sensitive information to frontend
- Full error details logged securely on server

✅ **Add `.env` to `.gitignore`:**

```bash
# Make sure .env is not committed to git
echo ".env" >> .gitignore
```

---

## Alternative Email Providers

If you don't want to use Gmail, you can use:

**Outlook/Hotmail:**
```
SMTP_SERVER=smtp-mail.outlook.com
SMTP_PORT=587
SMTP_USERNAME=your-email@outlook.com
SMTP_PASSWORD=your-password
```

**SendGrid:**
```
SMTP_SERVER=smtp.sendgrid.net
SMTP_PORT=587
SMTP_USERNAME=apikey
SMTP_PASSWORD=SG.xxxxxxxxxxxxx
```

**AWS SES, Mailgun, etc.** - Similar setup with their SMTP credentials

---

## Support

If you encounter issues:

1. Check logs: `tail -f logs/errors.log`
2. Test SMTP connection: Use the test curl command above
3. Verify environment variables are loaded: `echo $SMTP_USERNAME`
4. Restart the backend server after any .env changes

---

**That's it!** Bookings will now be emailed to Gayleen automatically. 📧✨
