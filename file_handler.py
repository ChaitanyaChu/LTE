#!/usr/bin/env python3
"""
Secure file upload handler for booking payment proofs.
"""

import os
import hashlib
import mimetypes
from pathlib import Path
from datetime import datetime
from typing import Optional, Tuple
import logging

logger = logging.getLogger(__name__)

# ============================================================
# File Upload Configuration
# ============================================================

UPLOAD_DIR = Path("data/uploads")
UPLOAD_DIR.mkdir(parents=True, exist_ok=True)

# File security settings
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB
ALLOWED_EXTENSIONS = {'.pdf', '.jpg', '.jpeg', '.png', '.gif', '.webp'}
ALLOWED_MIMETYPES = {
    'image/jpeg',
    'image/png',
    'image/gif',
    'image/webp',
    'application/pdf'
}

# Magic bytes (file signatures) for validation
MAGIC_BYTES = {
    b'\xFF\xD8\xFF': '.jpg',  # JPEG
    b'\x89PNG': '.png',        # PNG
    b'GIF8': '.gif',           # GIF
    b'RIFF': '.webp',          # WebP (RIFF format)
    b'%PDF': '.pdf',           # PDF
}


def validate_file_extension(filename: str) -> bool:
    """Validate file extension against whitelist."""
    if not filename:
        return False

    ext = Path(filename).suffix.lower()
    return ext in ALLOWED_EXTENSIONS


def validate_file_magic_bytes(file_bytes: bytes, filename: str) -> bool:
    """Validate file content matches declared type (magic bytes check)."""
    ext = Path(filename).suffix.lower()

    # Check magic bytes
    for magic, expected_ext in MAGIC_BYTES.items():
        if file_bytes.startswith(magic):
            # Verify extension matches magic bytes
            if ext == expected_ext or ext == '.jpg' and expected_ext == '.jpeg':
                return True

    return False


def validate_file_size(file_bytes: bytes) -> bool:
    """Validate file size doesn't exceed limit."""
    return len(file_bytes) <= MAX_FILE_SIZE


def generate_safe_filename(original_filename: str, booking_id: int) -> str:
    """
    Generate a secure filename.
    Format: booking_<id>_<timestamp>_<hash>.<ext>
    """
    # Get extension
    ext = Path(original_filename).suffix.lower()

    # Generate unique filename
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    file_hash = hashlib.sha256(original_filename.encode()).hexdigest()[:8]

    safe_filename = f"booking_{booking_id}_{timestamp}_{file_hash}{ext}"

    return safe_filename


def save_uploaded_file(
    file_bytes: bytes,
    original_filename: str,
    booking_id: int
) -> Tuple[bool, Optional[str], str]:
    """
    Save uploaded file securely.

    Args:
        file_bytes: Raw file content
        original_filename: Original filename from upload
        booking_id: Associated booking ID

    Returns:
        Tuple of (success: bool, file_path: Optional[str], message: str)
    """
    try:
        # 1. Validate extension
        if not validate_file_extension(original_filename):
            logger.warning(f"Invalid file extension: {original_filename}")
            return False, None, "Invalid file type. Only images and PDF allowed."

        # 2. Validate file size
        if not validate_file_size(file_bytes):
            logger.warning(f"File too large: {len(file_bytes)} bytes")
            return False, None, f"File too large. Maximum size is {MAX_FILE_SIZE // (1024*1024)}MB."

        # 3. Validate magic bytes
        if not validate_file_magic_bytes(file_bytes, original_filename):
            logger.warning(f"File magic bytes don't match extension: {original_filename}")
            return False, None, "File content doesn't match file type. Please upload a valid image or PDF."

        # 4. Generate safe filename
        safe_filename = generate_safe_filename(original_filename, booking_id)
        file_path = UPLOAD_DIR / safe_filename

        # 5. Save file
        with open(file_path, 'wb') as f:
            f.write(file_bytes)

        # 6. Set secure permissions (owner read/write only)
        os.chmod(file_path, 0o600)

        logger.info(f"File uploaded securely: {safe_filename} for booking {booking_id}")

        return True, str(file_path), "File uploaded successfully."

    except Exception as e:
        logger.error(f"Error saving file: {e}", exc_info=True)
        return False, None, "Error saving file. Please try again."


def delete_uploaded_file(file_path: str) -> bool:
    """Safely delete an uploaded file."""
    try:
        path = Path(file_path)

        # Verify file is in upload directory
        if not path.resolve().is_relative_to(UPLOAD_DIR.resolve()):
            logger.warning(f"Attempted to delete file outside upload directory: {file_path}")
            return False

        # Delete file
        path.unlink()
        logger.info(f"File deleted: {file_path}")
        return True

    except Exception as e:
        logger.error(f"Error deleting file: {e}")
        return False


def get_upload_info() -> dict:
    """Get upload configuration info."""
    return {
        "max_size_mb": MAX_FILE_SIZE // (1024 * 1024),
        "allowed_types": list(ALLOWED_EXTENSIONS),
        "upload_directory": str(UPLOAD_DIR),
    }
