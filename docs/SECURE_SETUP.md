# 🔒 Secure SQLite Setup - Quick Start

Your Light Touch Errands booking system now has **secure encrypted storage** with Row-Level Security (RLS) for customer data.

## What's New?

✅ **Encrypted SQLite Database** - All customer data encrypted at rest  
✅ **Application-Level RLS** - Secure admin access control  
✅ **Audit Logging** - Complete change history for compliance  
✅ **Admin Dashboard** - Beautiful interface to view bookings  
✅ **Email Notifications** - Still sends emails to Gayleen  

---

## 🚀 Getting Started

### 1. Start the Backend (Handles Bookings)

```bash
cd /Users/chay/Desktop/Light\ Touch\ Errands
python3 backend.py
```

This will:
- Initialize the secure SQLite database (auto-creates `data/bookings.db`)
- Generate encryption key (`data/.encryption_key`)
- Start listening for booking submissions

**Output:**
```
============================================================
Princeton address server is running
API:      http://127.0.0.1:8001
Database: data/bookings.db (encrypted)
...
============================================================
```

### 2. Start the Admin Dashboard (In Another Terminal)

```bash
cd /Users/chay/Desktop/Light\ Touch\ Errands
python3 admin.py
```

**First run** will generate a secure password:
```
============================================================
Admin Password Generated (SAVE THIS SECURELY):
Password: <random-16-character-password>
Access admin at: http://127.0.0.1:8002
============================================================
```

**⚠️ IMPORTANT**: Save this password somewhere secure (password manager, notes, etc.)

### 3. Access Admin Dashboard

Open in browser: **http://127.0.0.1:8002**

- Enter the password generated above
- View booking statistics
- See all bookings in a table
- Session expires after 8 hours automatically

---

## 🔐 Security Features Explained

### Encryption

**What's Encrypted:**
- Customer names
- Email addresses  
- Phone numbers

**What's NOT (but is safe):**
- Service type (e.g., "Grocery Pickup")
- Addresses (pickup/dropoff - safe information)
- Dates and times

**How It Works:**
```
Customer submits: "John Doe"
   ↓ [Fernet AES-128 Encryption]
Database stores: "gAAAAABm_abc123xyz..."
   ↓ [Automatic Decryption on Retrieval]
Admin sees: "John Doe"
```

### Row-Level Security (RLS)

**Application Level:**
- Admin dashboard has password protection
- Session tokens expire after 8 hours
- All access logged to audit trail
- No direct database access from frontend

**Database Level:**
- Foreign key constraints enforced
- Status tracking (pending/confirmed/completed)
- Audit log captures every change

---

## 📊 File Structure

```
Light Touch Errands/
├── backend.py              # Main booking server
├── admin.py                # Admin dashboard
├── database.py             # SQLite layer with encryption
├── data/
│   ├── bookings.db        # Encrypted database
│   ├── .encryption_key    # Encryption key (restricted)
│   └── .sessions/         # Admin session tokens
├── logs/
│   ├── server.log         # All server events
│   └── errors.log         # Errors only
└── SQLITE_SECURITY.md     # Detailed security docs
```

---

## 🧪 Test It Out

### Submit a Test Booking (Via Website)

1. Go to http://localhost:8000
2. Click "Book Now"
3. Fill in the form
4. Submit

### Submit a Test Booking (Via curl)

```bash
curl -X POST http://localhost:8001/book \
  -H "Content-Type: application/json" \
  -d '{
    "name": "John Doe",
    "email": "john@example.com",
    "phone": "(903) 555-1234",
    "service": "Grocery Pickup",
    "pickup_address": "123 Main St, Princeton, TX 75407",
    "dropoff_address": "456 Oak St, Princeton, TX 75407",
    "date_time": "2026-08-10 2:00 PM"
  }'
```

Response:
```json
{
  "success": true,
  "message": "Booking submitted successfully. Gayleen will contact you shortly to confirm."
}
```

### Check Admin Dashboard

1. Go to http://127.0.0.1:8002
2. Enter password
3. You should see the test booking in the table

---

## 💾 Backing Up Your Data

### Simple Backup

```bash
# Copy database and key
cp data/bookings.db data/bookings.backup.db
cp data/.encryption_key data/.encryption_key.backup
```

### Restore from Backup

```bash
# IMPORTANT: Stop the server first!
# Then restore:
cp data/bookings.backup.db data/bookings.db
```

### Export Bookings (Decrypted JSON)

```bash
python3 << 'EOF'
import json
from database import get_all_bookings

bookings = get_all_bookings(decrypt=True)
data = []
for b in bookings:
    b_dict = dict(b)
    # Convert datetime objects
    for key in b_dict:
        if hasattr(b_dict[key], 'isoformat'):
            b_dict[key] = b_dict[key].isoformat()
    data.append(b_dict)

with open('bookings_export.json', 'w') as f:
    json.dump(data, f, indent=2)

print(f'Exported {len(data)} bookings to bookings_export.json')
EOF
```

---

## 🔧 Common Tasks

### View All Bookings Programmatically

```bash
python3 << 'EOF'
from database import get_all_bookings

bookings = get_all_bookings(limit=100)
print(f"Total: {len(bookings)}")
for b in bookings:
    print(f"{b['customer_name']} - {b['status']}")
EOF
```

### Get Statistics

```bash
python3 << 'EOF'
from database import get_booking_statistics

stats = get_booking_statistics()
print(f"Total: {stats['total_bookings']}")
print(f"Pending: {stats['by_status'].get('pending', 0)}")
print(f"Confirmed: {stats['by_status'].get('confirmed', 0)}")
EOF
```

### Update Booking Status

```bash
python3 << 'EOF'
from database import update_booking_status

# Mark booking as confirmed
update_booking_status(
    booking_id=1,
    new_status="confirmed",
    notes="Customer called to confirm"
)
print("Booking status updated")
EOF
```

---

## ⚠️ Important Security Notes

### Encryption Key
- **Never** delete `data/.encryption_key`
- **Never** share it via email/chat
- **Back it up** to a secure location
- **Restrict permissions** (should be 0600)

### Admin Password
- **Save it** in a password manager
- **Never** share it in plain text
- **Change it** if you think it's been compromised

### Database File
- Keep `data/` in a secure location
- Restrict access (should be 0700 directory)
- Regular backups (at least weekly)
- Monitor for unauthorized access

### Production Deployment
- Use HTTPS for admin dashboard
- Store `data/` on encrypted volume
- Set up automated backups
- Monitor logs regularly
- Use PostgreSQL instead for scaling

---

## 🆘 Troubleshooting

### Backend won't start

Check Python version:
```bash
python3 --version  # Should be 3.9+
```

Check if port 8001 is in use:
```bash
lsof -i :8001
```

### Admin dashboard won't start

Check if port 8002 is in use:
```bash
lsof -i :8002
```

### Can't decrypt customer data

**Likely cause**: Lost encryption key  
**Solution**: You can't recover encrypted data without the key. Always backup `data/.encryption_key`!

### Database is slow

Optimize it:
```bash
python3 << 'EOF'
from database import get_db
conn = get_db()
conn.execute('VACUUM')
conn.execute('REINDEX')
conn.commit()
conn.close()
print("Database optimized")
EOF
```

---

## 📚 More Information

For detailed technical docs, see:
- **[SQLITE_SECURITY.md](SQLITE_SECURITY.md)** - Complete security architecture
- **[EMAIL_SETUP.md](EMAIL_SETUP.md)** - Email notification configuration
- **[PYDANTIC_VALIDATION.md](PYDANTIC_VALIDATION.md)** - Data validation rules

---

## ✅ Setup Checklist

- [ ] Backend starts without errors
- [ ] Database file created at `data/bookings.db`
- [ ] Encryption key created at `data/.encryption_key`
- [ ] Admin dashboard starts and generates password
- [ ] Can submit test booking via website
- [ ] Booking appears in admin dashboard
- [ ] Email notifications working (if configured)
- [ ] Backup taken of `data/` directory

---

**You're all set! Your booking data is now securely stored with military-grade encryption.** 🔒✨

Next steps:
1. Test submitting bookings via the website
2. Save the admin password somewhere secure
3. Set up automated backups
4. Monitor logs regularly
5. For production: consider adding HTTPS and PostgreSQL
