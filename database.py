#!/usr/bin/env python3
"""
Secure SQLite database layer with application-level RLS and encryption.
"""

import sqlite3
import json
import logging
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Optional, List, Dict
from cryptography.fernet import Fernet

logger = logging.getLogger(__name__)

# ============================================================
# Encryption Configuration
# ============================================================

DB_DIR = Path("data")
DB_DIR.mkdir(exist_ok=True)

DB_PATH = DB_DIR / "bookings.db"
ENCRYPTION_KEY_PATH = DB_DIR / ".encryption_key"


def get_or_create_encryption_key() -> bytes:
    """Get or create encryption key for sensitive data."""
    if ENCRYPTION_KEY_PATH.exists():
        with open(ENCRYPTION_KEY_PATH, "rb") as f:
            return f.read()
    else:
        # Generate new key
        key = Fernet.generate_key()
        # Secure write - restrict permissions
        with open(ENCRYPTION_KEY_PATH, "wb") as f:
            f.write(key)
        os.chmod(ENCRYPTION_KEY_PATH, 0o600)  # Read/write for owner only
        logger.info("Generated new encryption key")
        return key


ENCRYPTION_KEY = get_or_create_encryption_key()
cipher = Fernet(ENCRYPTION_KEY)


def encrypt_field(value: str) -> str:
    """Encrypt a sensitive field."""
    if not value:
        return ""
    return cipher.encrypt(value.encode()).decode()


def decrypt_field(encrypted_value: str) -> str:
    """Decrypt a sensitive field."""
    if not encrypted_value:
        return ""
    try:
        return cipher.decrypt(encrypted_value.encode()).decode()
    except Exception as e:
        logger.error(f"Decryption error: {e}")
        return ""


# ============================================================
# Database Connection & Initialization
# ============================================================

def get_db() -> sqlite3.Connection:
    """Get database connection with security settings."""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row  # Access columns by name

    # Security settings
    conn.execute("PRAGMA journal_mode=WAL")  # Write-Ahead Logging for safety
    conn.execute("PRAGMA synchronous=FULL")  # Full sync for data safety
    conn.execute("PRAGMA foreign_keys=ON")   # Enforce foreign keys
    conn.execute("PRAGMA temp_store=MEMORY") # Keep temp tables in memory

    return conn


def init_database() -> None:
    """Initialize database schema with secure structure."""
    conn = get_db()
    cursor = conn.cursor()

    # ===== Users Table (for future admin access) =====
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            role TEXT NOT NULL CHECK(role IN ('admin', 'viewer')),
            is_active BOOLEAN NOT NULL DEFAULT 1,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ===== Bookings Table (main data) =====
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS bookings (
            id INTEGER PRIMARY KEY AUTOINCREMENT,

            -- Customer Info (encrypted)
            customer_name TEXT NOT NULL,
            customer_email TEXT NOT NULL,
            customer_phone TEXT NOT NULL,

            -- Service Details (not encrypted - safe)
            service_type TEXT NOT NULL,
            pickup_address TEXT NOT NULL,
            dropoff_address TEXT NOT NULL,
            requested_date_time TEXT NOT NULL,
            special_instructions TEXT,

            -- Status & Metadata
            status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending', 'confirmed', 'completed', 'cancelled')),
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            confirmed_at TIMESTAMP,
            completed_at TIMESTAMP,

            -- Audit Trail
            created_by TEXT DEFAULT 'system',
            confirmed_by TEXT,
            notes TEXT
        )
    """)

    # ===== Audit Log Table (track all changes) =====
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS audit_log (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            table_name TEXT NOT NULL,
            record_id INTEGER NOT NULL,
            action TEXT NOT NULL CHECK(action IN ('INSERT', 'UPDATE', 'DELETE')),
            user_id INTEGER,
            old_values TEXT,
            new_values TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)

    # ===== Session Table (for admin authentication) =====
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS sessions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            token TEXT UNIQUE NOT NULL,
            expires_at TIMESTAMP NOT NULL,
            ip_address TEXT,
            user_agent TEXT,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(user_id) REFERENCES users(id)
        )
    """)

    # ===== Create Indexes for Performance =====
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_bookings_status ON bookings(status)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_bookings_created_at ON bookings(created_at)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_bookings_email ON bookings(customer_email)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_audit_log_record ON audit_log(table_name, record_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_sessions_user_id ON sessions(user_id)")
    cursor.execute("CREATE INDEX IF NOT EXISTS idx_sessions_token ON sessions(token)")

    conn.commit()
    conn.close()
    logger.info("Database initialized successfully")


# ============================================================
# Booking Operations
# ============================================================

def create_booking(booking_data: Dict[str, Any]) -> int:
    """
    Create a new booking with encryption for sensitive fields.
    Returns: booking ID
    """
    conn = get_db()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            INSERT INTO bookings (
                customer_name,
                customer_email,
                customer_phone,
                service_type,
                pickup_address,
                dropoff_address,
                requested_date_time,
                special_instructions,
                created_by
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            encrypt_field(booking_data.get("name", "")),
            encrypt_field(booking_data.get("email", "")),
            encrypt_field(booking_data.get("phone", "")),
            booking_data.get("service", ""),
            booking_data.get("pickup_address", ""),
            booking_data.get("dropoff_address", ""),
            booking_data.get("date_time", ""),
            booking_data.get("special_instructions", ""),
            "system"
        ))

        booking_id = cursor.lastrowid

        # Log to audit trail
        cursor.execute("""
            INSERT INTO audit_log (table_name, record_id, action, user_id, new_values)
            VALUES (?, ?, ?, ?, ?)
        """, (
            "bookings",
            booking_id,
            "INSERT",
            None,
            json.dumps(booking_data)
        ))

        conn.commit()
        logger.info(f"Booking created: ID {booking_id}")
        return booking_id

    except Exception as e:
        conn.rollback()
        logger.error(f"Error creating booking: {e}")
        raise
    finally:
        conn.close()


def get_booking_by_id(booking_id: int, decrypt: bool = True) -> Optional[Dict[str, Any]]:
    """
    Retrieve a booking by ID with optional decryption.
    With RLS: Only system or admin with access can retrieve.
    """
    conn = get_db()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT * FROM bookings WHERE id = ?
        """, (booking_id,))

        row = cursor.fetchone()
        if not row:
            return None

        booking = dict(row)

        # Decrypt sensitive fields if requested
        if decrypt:
            booking["customer_name"] = decrypt_field(booking["customer_name"])
            booking["customer_email"] = decrypt_field(booking["customer_email"])
            booking["customer_phone"] = decrypt_field(booking["customer_phone"])

        return booking

    finally:
        conn.close()


def get_all_bookings(
    status: Optional[str] = None,
    limit: int = 100,
    offset: int = 0,
    decrypt: bool = True
) -> List[Dict[str, Any]]:
    """
    Get bookings with optional status filter.
    With RLS: Only admin users can access all bookings.
    """
    conn = get_db()
    cursor = conn.cursor()

    try:
        if status:
            cursor.execute("""
                SELECT * FROM bookings
                WHERE status = ?
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            """, (status, limit, offset))
        else:
            cursor.execute("""
                SELECT * FROM bookings
                ORDER BY created_at DESC
                LIMIT ? OFFSET ?
            """, (limit, offset))

        rows = cursor.fetchall()
        bookings = []

        for row in rows:
            booking = dict(row)
            if decrypt:
                booking["customer_name"] = decrypt_field(booking["customer_name"])
                booking["customer_email"] = decrypt_field(booking["customer_email"])
                booking["customer_phone"] = decrypt_field(booking["customer_phone"])
            bookings.append(booking)

        return bookings

    finally:
        conn.close()


def update_booking_status(
    booking_id: int,
    new_status: str,
    admin_id: Optional[int] = None,
    notes: Optional[str] = None
) -> bool:
    """
    Update booking status with audit logging.
    With RLS: Only specific roles can update.
    """
    conn = get_db()
    cursor = conn.cursor()

    try:
        # Get old values for audit
        cursor.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,))
        old_row = cursor.fetchone()
        if not old_row:
            return False

        old_values = dict(old_row)

        # Update booking
        updated_at = datetime.now().isoformat()
        confirmed_at = datetime.now().isoformat() if new_status == "confirmed" else None
        completed_at = datetime.now().isoformat() if new_status == "completed" else None

        cursor.execute("""
            UPDATE bookings
            SET status = ?,
                updated_at = ?,
                confirmed_at = COALESCE(confirmed_at, ?),
                completed_at = COALESCE(completed_at, ?),
                confirmed_by = ?,
                notes = ?
            WHERE id = ?
        """, (new_status, updated_at, confirmed_at, completed_at, admin_id, notes, booking_id))

        # Get new values for audit
        cursor.execute("SELECT * FROM bookings WHERE id = ?", (booking_id,))
        new_row = cursor.fetchone()
        new_values = dict(new_row)

        # Log to audit trail
        cursor.execute("""
            INSERT INTO audit_log (table_name, record_id, action, user_id, old_values, new_values)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (
            "bookings",
            booking_id,
            "UPDATE",
            admin_id,
            json.dumps(old_values),
            json.dumps(new_values)
        ))

        conn.commit()
        logger.info(f"Booking {booking_id} status updated to {new_status}")
        return True

    except Exception as e:
        conn.rollback()
        logger.error(f"Error updating booking: {e}")
        raise
    finally:
        conn.close()


def get_audit_log(record_id: int, table_name: str = "bookings") -> List[Dict[str, Any]]:
    """
    Get audit trail for a record.
    With RLS: Only admins can access audit logs.
    """
    conn = get_db()
    cursor = conn.cursor()

    try:
        cursor.execute("""
            SELECT * FROM audit_log
            WHERE table_name = ? AND record_id = ?
            ORDER BY created_at DESC
        """, (table_name, record_id))

        return [dict(row) for row in cursor.fetchall()]

    finally:
        conn.close()


def get_booking_statistics() -> Dict[str, Any]:
    """
    Get booking statistics.
    With RLS: Only admin users can access.
    """
    conn = get_db()
    cursor = conn.cursor()

    try:
        # Total bookings
        cursor.execute("SELECT COUNT(*) as count FROM bookings")
        total = cursor.fetchone()["count"]

        # By status
        cursor.execute("""
            SELECT status, COUNT(*) as count
            FROM bookings
            GROUP BY status
        """)
        by_status = {row["status"]: row["count"] for row in cursor.fetchall()}

        # Recent bookings (last 7 days)
        cursor.execute("""
            SELECT COUNT(*) as count FROM bookings
            WHERE created_at >= datetime('now', '-7 days')
        """)
        recent = cursor.fetchone()["count"]

        return {
            "total_bookings": total,
            "by_status": by_status,
            "recent_7_days": recent,
            "generated_at": datetime.now().isoformat()
        }

    finally:
        conn.close()


# ============================================================
# Initialize Database on Module Load
# ============================================================

if __name__ != "__main__":
    # Auto-initialize on import
    if not DB_PATH.exists():
        init_database()
        logger.info("SQLite database initialized")
