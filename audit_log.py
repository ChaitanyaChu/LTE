"""
Audit logging system for Light Touch Errands booking platform.
Tracks admin actions, security events, and system changes.
"""

import json
import logging
from datetime import datetime
from pathlib import Path
from typing import Optional, Dict, Any
from enum import Enum


class AuditEventType(Enum):
    """Types of events to audit."""
    ADMIN_LOGIN_SUCCESS = "admin_login_success"
    ADMIN_LOGIN_FAILURE = "admin_login_failure"
    BOOKING_STATUS_CHANGE = "booking_status_change"
    BOOKING_CREATED = "booking_created"
    CONFIG_TOGGLE_BOOKINGS = "config_toggle_bookings"
    CONFIG_UPDATE_MESSAGE = "config_update_message"
    BOOKING_DELETED = "booking_deleted"
    EXPORT_DATA = "export_data"
    SYSTEM_ERROR = "system_error"
    UNAUTHORIZED_ACCESS = "unauthorized_access"


class AuditLogger:
    """Centralized audit logging for security and compliance."""

    def __init__(self, log_dir: str = "logs"):
        """Initialize audit logger."""
        self.log_dir = Path(log_dir)
        self.log_dir.mkdir(exist_ok=True)

        # Setup file logger
        self.audit_file = self.log_dir / "audit.log"
        self.setup_file_logger()

        # Setup JSON logger for structured data
        self.json_file = self.log_dir / "audit.json"

    def setup_file_logger(self):
        """Configure file logging."""
        handler = logging.FileHandler(self.audit_file)
        formatter = logging.Formatter(
            '%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            datefmt='%Y-%m-%d %H:%M:%S'
        )
        handler.setFormatter(formatter)

        self.logger = logging.getLogger('audit')
        self.logger.setLevel(logging.INFO)
        self.logger.addHandler(handler)

    def log_event(
        self,
        event_type: AuditEventType,
        details: Dict[str, Any],
        ip_address: Optional[str] = None,
        user_agent: Optional[str] = None,
        severity: str = "INFO"
    ) -> None:
        """
        Log an audit event.

        Args:
            event_type: Type of event from AuditEventType enum
            details: Event-specific details (dict)
            ip_address: Client IP address
            user_agent: Browser user agent
            severity: INFO, WARNING, CRITICAL
        """
        timestamp = datetime.utcnow().isoformat()

        audit_record = {
            "timestamp": timestamp,
            "event_type": event_type.value,
            "severity": severity,
            "details": details,
            "ip_address": ip_address,
            "user_agent": user_agent,
        }

        # Write to JSON log (machine-readable)
        self._write_json_log(audit_record)

        # Write to text log
        summary = f"{event_type.value} | {json.dumps(details)}"
        if ip_address:
            summary += f" | IP: {ip_address}"

        if severity == "CRITICAL":
            self.logger.critical(summary)
        elif severity == "WARNING":
            self.logger.warning(summary)
        else:
            self.logger.info(summary)

    def _write_json_log(self, record: Dict[str, Any]) -> None:
        """Append record to JSON log file."""
        try:
            with open(self.json_file, 'a') as f:
                f.write(json.dumps(record) + '\n')
        except Exception as e:
            self.logger.error(f"Failed to write JSON log: {str(e)}")

    def get_recent_events(self, limit: int = 100) -> list:
        """
        Get recent audit events.

        Args:
            limit: Number of events to return

        Returns:
            List of audit records (newest first)
        """
        if not self.json_file.exists():
            return []

        events = []
        try:
            with open(self.json_file, 'r') as f:
                for line in f:
                    if line.strip():
                        events.append(json.loads(line))
        except Exception as e:
            self.logger.error(f"Failed to read audit logs: {str(e)}")

        # Return newest first
        return list(reversed(events))[-limit:]

    def log_admin_login(
        self,
        success: bool,
        ip_address: Optional[str] = None,
        error: Optional[str] = None
    ) -> None:
        """Log admin login attempt."""
        event_type = AuditEventType.ADMIN_LOGIN_SUCCESS if success else AuditEventType.ADMIN_LOGIN_FAILURE
        details = {"action": "admin_login"}
        if error:
            details["error"] = error

        severity = "INFO" if success else "WARNING"
        self.log_event(event_type, details, ip_address, severity=severity)

    def log_booking_status_change(
        self,
        booking_id: int,
        old_status: str,
        new_status: str,
        ip_address: Optional[str] = None
    ) -> None:
        """Log booking status change."""
        self.log_event(
            AuditEventType.BOOKING_STATUS_CHANGE,
            {
                "booking_id": booking_id,
                "old_status": old_status,
                "new_status": new_status,
                "timestamp_utc": datetime.utcnow().isoformat()
            },
            ip_address
        )

    def log_booking_created(
        self,
        booking_id: int,
        customer_email: str,
        service_type: str,
        ip_address: Optional[str] = None
    ) -> None:
        """Log new booking creation."""
        self.log_event(
            AuditEventType.BOOKING_CREATED,
            {
                "booking_id": booking_id,
                "customer_email": customer_email,
                "service_type": service_type,
                "timestamp_utc": datetime.utcnow().isoformat()
            },
            ip_address
        )

    def log_config_change(
        self,
        config_type: str,
        old_value: Any,
        new_value: Any,
        ip_address: Optional[str] = None
    ) -> None:
        """Log configuration changes."""
        event_type = (
            AuditEventType.CONFIG_TOGGLE_BOOKINGS if config_type == "bookings_enabled"
            else AuditEventType.CONFIG_UPDATE_MESSAGE
        )

        self.log_event(
            event_type,
            {
                "config_type": config_type,
                "old_value": str(old_value)[:200],  # Limit size
                "new_value": str(new_value)[:200],
                "timestamp_utc": datetime.utcnow().isoformat()
            },
            ip_address
        )

    def log_error(
        self,
        error_message: str,
        error_type: str,
        endpoint: Optional[str] = None,
        ip_address: Optional[str] = None
    ) -> None:
        """Log system errors."""
        self.log_event(
            AuditEventType.SYSTEM_ERROR,
            {
                "error_type": error_type,
                "error_message": error_message[:500],
                "endpoint": endpoint,
                "timestamp_utc": datetime.utcnow().isoformat()
            },
            ip_address,
            severity="CRITICAL"
        )

    def log_unauthorized_access(
        self,
        attempt_type: str,
        ip_address: Optional[str] = None,
        details: Optional[Dict] = None
    ) -> None:
        """Log unauthorized access attempts."""
        log_details = {"attempt_type": attempt_type}
        if details:
            log_details.update(details)

        self.log_event(
            AuditEventType.UNAUTHORIZED_ACCESS,
            log_details,
            ip_address,
            severity="WARNING"
        )


# Global audit logger instance
audit_logger = None


def get_audit_logger() -> AuditLogger:
    """Get or create the global audit logger."""
    global audit_logger
    if audit_logger is None:
        audit_logger = AuditLogger()
    return audit_logger
