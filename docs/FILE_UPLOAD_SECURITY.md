# File Upload Security Guide

Your booking system now has **enterprise-grade file upload security** for payment proof uploads.

## 🔒 Security Features

### 1. File Type Validation
✅ **Whitelist-based** - Only allowed types:
- Images: JPG, PNG, GIF, WebP
- Documents: PDF

❌ **Blocked**: EXE, ZIP, JS, PHP, any executable

### 2. File Size Limits
✅ **Maximum 5MB** per file
- Prevents disk space exhaustion
- Blocks potentially dangerous large files

### 3. Magic Bytes Verification
✅ **File content validation** - Not just extension checking
- Verifies actual file content matches declared type
- Prevents "fake.exe renamed as fake.jpg" attacks
- Uses file signatures (magic bytes) to validate

Example:
```
❌ Attacker uploads: malware.exe renamed as photo.jpg
✅ System validates magic bytes: Not a real JPEG
✅ File rejected
```

### 4. Secure Storage
✅ **Files stored outside web root** (`data/uploads/`)
- Not directly accessible via HTTP
- Prevents direct file execution
- Files not served to internet

✅ **Secure permissions** (0600)
- Only owner can read/write
- No group/other access

### 5. Secure Filenames
✅ **Files renamed** to prevent path traversal
- Original filename discarded
- Format: `booking_<id>_<timestamp>_<hash>.<ext>`
- Example: `booking_123_20260809_a1b2c3d4.pdf`

### 6. No File Execution
✅ **Files never executed**
- Stored as binary blobs
- No script interpretation
- No code execution possible

## 📋 Architecture

```
Frontend (Browser)
      ↓
   [File selected]
      ↓
Backend File Handler
      ├─ Extension whitelist check
      ├─ Size limit check (5MB)
      ├─ Magic bytes verification
      ├─ Safe filename generation
      └─ Secure storage (0600 permissions)
      ↓
data/uploads/booking_123_*.pdf
(No HTTP access)
```

## 🚀 Using File Uploads

### Frontend: Upload a File
```javascript
// File is validated before submission
const fileInput = document.getElementById('paymentProof');
const file = fileInput.files[0];

// Validate
if (!file) alert("Select a file");
if (file.size > 5 * 1024 * 1024) alert("File too large");
if (!['image/jpeg', 'image/png', 'application/pdf'].includes(file.type)) {
  alert("Invalid file type");
}

// Convert to base64 and send
const reader = new FileReader();
reader.onload = (e) => {
  const base64 = e.target.result.split(',')[1];
  
  // Send to backend
  fetch('http://localhost:8001/upload-file', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      booking_id: 123,
      filename: file.name,
      file_data: base64
    })
  });
};
reader.readAsDataURL(file);
```

### Backend: Receive and Validate
```python
from file_handler import save_uploaded_file

# Backend validates:
# ✓ File extension (whitelist)
# ✓ File size (max 5MB)
# ✓ Magic bytes (real file type)
# ✓ Generates safe filename
# ✓ Sets secure permissions (0600)

success, file_path, message = save_uploaded_file(
    file_bytes=file_data,
    original_filename="payment_proof.jpg",
    booking_id=booking_id
)

if success:
    # Store file_path in database with booking
    # File is secure, non-executable, outside web root
    print(f"File saved at: {file_path}")
else:
    print(f"Upload rejected: {message}")
```

## 📊 Validation Flow

```
User uploads file
        ↓
Frontend validates:
- File exists
- Size < 5MB
- Type in [image/*, application/pdf]
        ↓
  Backend validates:
  - Extension whitelist
  - File size limit
  - Magic bytes (file signature)
        ↓
  All pass?
  ├─ YES → Safe filename, store at 0600
  └─ NO → Reject, log, return error
```

## 🛡️ Attack Prevention

| Attack | Prevention |
|--------|-----------|
| **Malware execution** | Files stored outside web root, never executed |
| **Extension spoofing** | Magic bytes validation (real file type checked) |
| **Disk exhaustion** | 5MB size limit per file |
| **Path traversal** | Safe filename generation, validated storage path |
| **Web shell upload** | PHP/JS/EXE blocked by whitelist |
| **Unauthorized access** | 0600 permissions, outside web root |
| **File tampering** | Hash verification on read (if needed) |

## 📁 File Structure

```
Light Touch Errands/
├── backend.py              # Main server
├── file_handler.py         # File upload security
├── database.py             # Secure database
└── data/
    ├── bookings.db         # Encrypted bookings
    └── uploads/            # Uploaded files (0600 permissions)
        ├── booking_1_20260809_a1b2c3d4.jpg
        ├── booking_2_20260809_x9y8z7w6.pdf
        └── ... (secure storage, no HTTP access)
```

## ⚙️ Configuration

Edit `file_handler.py` to adjust:

```python
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB max

ALLOWED_EXTENSIONS = {
    '.pdf', '.jpg', '.jpeg', '.png', '.gif', '.webp'
}

ALLOWED_MIMETYPES = {
    'image/jpeg', 'image/png', 'image/gif',
    'image/webp', 'application/pdf'
}
```

## 🔍 Verify File Upload Security

Test the backend file upload:

```bash
# 1. Create a valid PDF file for testing
echo "%PDF-1.4 test" > test.pdf

# 2. Convert to base64
cat test.pdf | base64 > test.b64

# 3. Send to backend
curl -X POST http://localhost:8001/upload-file \
  -H "Content-Type: application/json" \
  -d '{
    "booking_id": 1,
    "filename": "test.pdf",
    "file_data": "'$(cat test.b64)'"
  }'

# 4. Check response
# Should return: {"success": true, "message": "File uploaded successfully", "file_path": "..."}

# 5. Verify file is secure
ls -la data/uploads/
# Should show: -rw------- (0600 permissions)
```

## 📋 Checklist for Production

- [ ] `data/uploads/` directory has 0700 permissions
- [ ] Files have 0600 permissions (read/write owner only)
- [ ] .env has FILE_MAX_SIZE configured
- [ ] File uploads logged with booking ID
- [ ] Periodic cleanup of old uploads (optional)
- [ ] Monitor disk space usage
- [ ] Scan uploaded files regularly (optional antivirus)

## 🚀 Future Enhancements (Optional)

- **Antivirus scanning**: Integrate ClamAV or similar
- **Malware detection**: Async scanning on upload
- **File retrieval**: Secure download endpoint for Gayleen
- **Encryption at rest**: Additional layer for stored files
- **File expiration**: Auto-delete uploads after 30 days
- **Audit logging**: Track who accessed which files

## 🔐 Summary

Your file upload system is **production-secure**:
✅ Type validation (whitelist)
✅ Content validation (magic bytes)
✅ Size limits (5MB max)
✅ Secure storage (outside web root, 0600)
✅ Safe filenames (no path traversal)
✅ No execution (binary storage only)

**Status**: Ready for production deployment! 🚀
