# 🎯 Booking Form Control Feature

## Overview

The admin can now **enable/disable the booking form** from the admin dashboard without any code changes. This is useful for:
- ✅ Maintenance windows
- ✅ Temporary unavailability 
- ✅ High demand periods
- ✅ Special circumstances

When bookings are disabled, customers see a professional maintenance message instead of the booking form.

---

## 🔧 Features

### 1. **Enable/Disable Bookings**
- One-click toggle in admin dashboard
- Requires admin password authentication
- Changes take effect immediately across all devices

### 2. **Custom Maintenance Messages**
- Set a custom message shown to customers
- Update anytime without code changes
- Message is displayed prominently when bookings are disabled

### 3. **Automatic Form Status Check**
- Frontend checks booking status on page load
- If disabled, shows maintenance message instead of form
- All API endpoints still return HTTP 503 for booking attempts

### 4. **Persistent Configuration**
- Settings saved to `config.json`
- Survives server restarts
- No database writes (keeps your bill low)

---

## 📋 How to Use

### From Admin Dashboard

**Access Admin Dashboard:**
```
http://localhost:8002
```

**Toggle Bookings:**
1. Log in with admin password
2. Scroll to "System Controls" section
3. Click "🟢 Bookings ENABLED" or "🔴 Bookings DISABLED" button
4. Enter admin password when prompted
5. Button updates to show new status

**Update Maintenance Message:**
1. In "System Controls" section, enter your message in the text box
2. Click "Update Message" button
3. Enter admin password when prompted
4. Message is saved and will display when bookings are disabled

### From Command Line

**Toggle Bookings On/Off:**
```bash
curl -X POST http://localhost:8001/toggle-bookings \
  -H "Content-Type: application/json" \
  -d '{"password":"admin"}'
```

Response:
```json
{
  "success": true,
  "message": "Bookings are now ENABLED",
  "bookings_enabled": true
}
```

**Update Maintenance Message:**
```bash
curl -X POST http://localhost:8001/update-maintenance-message \
  -H "Content-Type: application/json" \
  -d '{
    "password":"admin",
    "message":"We are experiencing high demand. Bookings will resume at 5 PM."
  }'
```

**Check Current Status:**
```bash
curl http://localhost:8001/get-config
```

Response:
```json
{
  "bookings_enabled": true,
  "maintenance_message": "We are experiencing high demand. Bookings will resume at 5 PM."
}
```

---

## 🎨 What Customers See

### When Bookings Are ENABLED
Customers see the normal booking form with all fields and functionality.

### When Bookings Are DISABLED
Customers see:
```
⚠️ Bookings Temporarily Unavailable

[Your custom maintenance message here]

Please check back later or contact us directly for urgent requests.
```

The message is displayed in a yellow warning box on the booking page.

---

## 🔐 Security

- **Password Protected**: All control endpoints require admin password
- **No Sensitive Data**: Maintenance message is public (customers see it)
- **Safe Attempts**: Failed auth attempts are logged but don't expose information
- **Configuration File**: `config.json` is not in git (safe to commit)

---

## 📁 Technical Details

### New Endpoints

**GET /get-config** (Public)
- Returns current booking status and maintenance message
- Used by frontend on page load
- Example:
  ```bash
  curl http://localhost:8001/get-config
  ```

**POST /toggle-bookings** (Admin)
- Toggles bookings on/off
- Requires: `password` field
- Updates: `config.json`
- Returns: Success status and new state

**POST /update-maintenance-message** (Admin)
- Updates maintenance message
- Requires: `password` and `message` fields
- Updates: `config.json`
- Returns: Success status

### Files Modified

- **backend.py**: Added config loading, endpoints, and handlers
- **admin.py**: Added admin controls UI and JavaScript functions
- **js/app.js**: Added booking status check on page load
- **config.json**: New file storing current settings

### Configuration File (config.json)
```json
{
  "bookings_enabled": true,
  "maintenance_message": "We're currently under maintenance. Please try again later."
}
```

---

## 📊 Usage Examples

### Scenario 1: Maintenance Window
```bash
# Disable bookings
curl -X POST http://localhost:8001/toggle-bookings \
  -H "Content-Type: application/json" \
  -d '{"password":"admin"}'

# Set maintenance message
curl -X POST http://localhost:8001/update-maintenance-message \
  -H "Content-Type: application/json" \
  -d '{
    "password":"admin",
    "message":"We are performing scheduled maintenance. Services resume at 6 PM."
  }'

# ... perform maintenance ...

# Re-enable bookings
curl -X POST http://localhost:8001/toggle-bookings \
  -H "Content-Type: application/json" \
  -d '{"password":"admin"}'
```

### Scenario 2: High Demand
```bash
# Update message
curl -X POST http://localhost:8001/update-maintenance-message \
  -H "Content-Type: application/json" \
  -d '{
    "password":"admin",
    "message":"Thank you for your interest! We are currently at capacity. New bookings open at 9 AM tomorrow."
  }'

# Disable bookings
curl -X POST http://localhost:8001/toggle-bookings \
  -H "Content-Type: application/json" \
  -d '{"password":"admin"}'

# Later, re-enable
curl -X POST http://localhost:8001/toggle-bookings \
  -H "Content-Type: application/json" \
  -d '{"password":"admin"}'
```

---

## ✅ Testing

### Test 1: Check Config Endpoint
```bash
curl http://localhost:8001/get-config
```
Expected: Returns current config

### Test 2: Toggle Bookings
```bash
# Should succeed
curl -X POST http://localhost:8001/toggle-bookings \
  -H "Content-Type: application/json" \
  -d '{"password":"admin"}'

# Should fail - wrong password
curl -X POST http://localhost:8001/toggle-bookings \
  -H "Content-Type: application/json" \
  -d '{"password":"wrong"}'
```

### Test 3: Frontend Check
1. Open website: `http://localhost:8000`
2. Navigate to booking page
3. Form should display normally
4. Toggle bookings off via admin dashboard
5. Refresh booking page
6. Maintenance message should appear
7. Toggle bookings on
8. Refresh - form should reappear

---

## 🔄 How It Works

```
User visits website
         ↓
Frontend loads (/get-config)
         ↓
Check bookings_enabled?
    ↙           ↘
  YES           NO
   ↓             ↓
Show Form    Show Maintenance
             Message
```

---

## 💡 Pro Tips

1. **Before deploying updates**: Disable bookings, deploy, then re-enable
2. **Customer communication**: Update maintenance message before disabling
3. **Quick enable/disable**: Use command line for faster toggle
4. **Monitor status**: Check `/get-config` endpoint in monitoring tools
5. **Custom messages**: Be specific about when bookings return

---

## 🚀 Production Ready

This feature is production-ready and includes:
- ✅ Error handling for config file issues
- ✅ Automatic config file creation
- ✅ Admin password authentication
- ✅ Logging of all changes
- ✅ Frontend graceful handling
- ✅ Backend request blocking when disabled
- ✅ No database writes (cost savings)

---

## FAQ

**Q: Will bookings automatically re-enable?**
A: No, you must manually toggle them. This prevents accidental re-enabling.

**Q: Can customers bypass the disabled booking form?**
A: No, the backend blocks all booking requests with HTTP 503 when disabled.

**Q: Will this affect existing bookings?**
A: No, disabling only prevents NEW bookings. Existing bookings remain unchanged.

**Q: Where are settings stored?**
A: In `config.json` in the project root. This file is not in git for safety.

**Q: Can I set different messages for different times?**
A: Currently no, but you can manually update the message as needed via API.

**Q: Do I need to restart the server to apply changes?**
A: No, changes take effect immediately.

---

## 🆘 Troubleshooting

**Issue: "Unauthorized" error when toggling**
- Solution: Verify password is exactly "admin" (case-sensitive)

**Issue: Admin dashboard doesn't show toggle button**
- Solution: Clear browser cache and reload, or hard refresh (Cmd+Shift+R)

**Issue: Bookings remain disabled after restart**
- Solution: This is expected. Settings are persistent in config.json.

**Issue: Frontend still shows form when bookings disabled**
- Solution: Hard refresh browser (Ctrl+Shift+R or Cmd+Shift+R)

---

## 📞 Support

For issues or questions about this feature, check the logs:
```bash
tail -f logs/server.log  # Backend logs
```

Look for entries with "toggle" or "maintenance" to see all config changes.
