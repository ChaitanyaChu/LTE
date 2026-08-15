#!/usr/bin/env python3

import json
import logging
import os
import smtplib
import time
import urllib.error
import urllib.parse
import urllib.request
from collections import defaultdict
from datetime import datetime, timedelta
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText
from email.mime.base import MIMEBase
from email import encoders
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Lock
from typing import Any, Optional
from urllib.parse import urlparse

from pydantic import BaseModel, Field, EmailStr, validator

# Import database module for secure SQLite storage
from database import init_database, create_booking, get_booking_statistics, update_booking_status

# Import file handler for secure uploads
from file_handler import save_uploaded_file, get_upload_info

# Import audit logger for security tracking
from audit_log import get_audit_logger


# ============================================================
# Logging Configuration
# ============================================================

LOG_DIR = Path("logs")
LOG_DIR.mkdir(exist_ok=True)

# Configure logging
server_handler = logging.FileHandler(LOG_DIR / "server.log")
server_handler.setLevel(logging.INFO)

errors_handler = logging.FileHandler(LOG_DIR / "errors.log")
errors_handler.setLevel(logging.ERROR)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[server_handler, errors_handler]
)

logger = logging.getLogger(__name__)
logger.info("Server starting up")

# ============================================================
# Configuration Management
# ============================================================

CONFIG_FILE = Path("config.json")

def load_config() -> dict:
    """Load configuration from config.json."""
    if CONFIG_FILE.exists():
        try:
            with open(CONFIG_FILE, 'r') as f:
                return json.load(f)
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return {"bookings_enabled": True, "maintenance_message": "Under maintenance"}
    return {"bookings_enabled": True, "maintenance_message": "Under maintenance"}

def save_config(config: dict) -> bool:
    """Save configuration to config.json."""
    try:
        with open(CONFIG_FILE, 'w') as f:
            json.dump(config, f, indent=2)
        logger.info(f"Config saved: bookings_enabled={config.get('bookings_enabled')}")
        return True
    except Exception as e:
        logger.error(f"Error saving config: {e}")
        return False

# Load initial config
SYSTEM_CONFIG = load_config()

# ============================================================
# Rate Limiting Configuration
# ============================================================

class RateLimiter:
    """Simple in-memory rate limiter for API endpoints."""

    def __init__(self, max_requests: int = 100, window_seconds: int = 60):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests = defaultdict(list)
        self.lock = Lock()

    def is_allowed(self, identifier: str) -> bool:
        """Check if a request from the given identifier is allowed."""
        with self.lock:
            now = time.time()
            cutoff_time = now - self.window_seconds

            # Clean old requests
            self.requests[identifier] = [
                req_time for req_time in self.requests[identifier]
                if req_time > cutoff_time
            ]

            # Check limit
            if len(self.requests[identifier]) >= self.max_requests:
                logger.warning(f"Rate limit exceeded for {identifier}")
                return False

            # Record this request
            self.requests[identifier].append(now)
            return True

    def get_remaining(self, identifier: str) -> int:
        """Get remaining requests for identifier."""
        with self.lock:
            now = time.time()
            cutoff_time = now - self.window_seconds

            active_requests = [
                req_time for req_time in self.requests[identifier]
                if req_time > cutoff_time
            ]

            return max(0, self.max_requests - len(active_requests))

# Initialize rate limiters for different endpoints
rate_limiter_suggest = RateLimiter(max_requests=50, window_seconds=60)
rate_limiter_geocode = RateLimiter(max_requests=50, window_seconds=60)
rate_limiter_book = RateLimiter(max_requests=20, window_seconds=60)

# ============================================================
# ADMIN ACCESS CONTROL - IP WHITELISTING
# ============================================================
def get_admin_whitelist() -> list[str]:
    """Get admin IP whitelist from environment variable.

    Format: ADMIN_WHITELIST="192.168.1.100,203.0.113.50,198.51.100.0/24"
    Returns empty list if not set (falls back to Nginx IP filtering)
    """
    whitelist_str = os.getenv("ADMIN_WHITELIST", "").strip()
    if not whitelist_str:
        return []
    return [ip.strip() for ip in whitelist_str.split(",") if ip.strip()]

def is_ip_whitelisted(client_ip: str, whitelist: list[str]) -> bool:
    """Check if client IP is in whitelist.

    Supports:
    - Exact IP: 192.168.1.100
    - CIDR range: 192.168.1.0/24
    - Any IP: * (for development only)
    """
    if not whitelist:
        return True  # No whitelist configured, allow all

    if "*" in whitelist:  # Wildcard for development
        return True

    try:
        from ipaddress import ip_address, ip_network

        client = ip_address(client_ip)

        for allowed in whitelist:
            if "/" in allowed:  # CIDR range
                if client in ip_network(allowed, strict=False):
                    return True
            else:  # Exact IP
                if client == ip_address(allowed):
                    return True
    except Exception as e:
        logger.error(f"Error checking IP whitelist: {e}")

    return False

# Load admin whitelist from environment
ADMIN_WHITELIST = get_admin_whitelist()

# ============================================================
# Email Configuration (loaded after .env is read)
# ============================================================
# These are set after load_env() is called below

# ============================================================
# Pydantic Validation Models
# ============================================================

class SuggestionRequest(BaseModel):
    """Validate address suggestion requests."""
    query: str = Field(
        ...,
        min_length=1,
        max_length=500,
        description="Address query string"
    )

    class Config:
        str_strip_whitespace = True

    @validator('query')
    def validate_query(cls, v):
        # Remove multiple spaces
        v = " ".join(v.strip().split())
        if len(v) < 3:
            raise ValueError("Query must be at least 3 characters")
        return v


class GeocodeRequest(BaseModel):
    """Validate address geocoding requests."""
    place_id: Optional[str] = Field(
        None,
        max_length=500,
        description="Google Place ID"
    )
    address: Optional[str] = Field(
        None,
        min_length=1,
        max_length=500,
        description="Full address string"
    )

    class Config:
        str_strip_whitespace = True

    @validator('place_id', 'address', pre=True, always=True)
    def validate_at_least_one(cls, v, values):
        if not v:
            return v
        if isinstance(v, str):
            return v.strip()
        return v

    def check_has_required(self):
        if not self.place_id and not self.address:
            raise ValueError("Provide either place_id or address.")


class BookingRequest(BaseModel):
    """Validate booking submission requests."""
    name: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Customer full name"
    )
    email: EmailStr = Field(
        ...,
        description="Customer email address"
    )
    phone: str = Field(
        ...,
        min_length=10,
        max_length=20,
        description="Customer phone number"
    )
    service: str = Field(
        ...,
        min_length=1,
        max_length=100,
        description="Service type requested"
    )
    pickup_address: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description="Pickup location"
    )
    dropoff_address: str = Field(
        ...,
        min_length=5,
        max_length=500,
        description="Dropoff location"
    )
    date_time: str = Field(
        ...,
        min_length=1,
        max_length=50,
        description="Requested service date and time"
    )
    special_instructions: Optional[str] = Field(
        None,
        max_length=1000,
        description="Additional instructions"
    )

    class Config:
        str_strip_whitespace = True

    @validator('phone')
    def validate_phone(cls, v):
        """Validate phone number format (US format: 10 digits)."""
        # Extract only digits
        digits = ''.join(filter(str.isdigit, v))

        # Check if valid US phone (10 digits)
        if len(digits) != 10:
            raise ValueError('Phone number must contain exactly 10 digits.')

        # Check if first digit is not 0 or 1 (invalid area codes)
        if digits[0] in ('0', '1'):
            raise ValueError('Invalid phone number format.')

        return v

    @validator('name', 'service')
    def validate_name_service(cls, v):
        # Remove extra whitespace
        v = " ".join(v.strip().split())
        # Check for reasonable length after cleanup
        if len(v) < 1:
            raise ValueError("Field cannot be empty")
        return v


def send_booking_email(booking_data: dict[str, Any]) -> bool:
    """
    Send booking confirmation email to Gayleen.
    Returns True if successful, False otherwise.
    """
    try:
        if TEST_MODE:
            logger.info(f"[TEST MODE] Email skipped for booking from {booking_data.get('name', 'Unknown')}")
            return True

        if not SMTP_USERNAME or not SMTP_PASSWORD:
            logger.warning("Email credentials not configured - booking notification skipped")
            return False

        # Format the email content
        service_type = booking_data.get("service", "Not specified")
        pickup_address = booking_data.get("pickup_address", "Not provided")
        dropoff_address = booking_data.get("dropoff_address", "Not provided")
        date_time = booking_data.get("date_time", "Not specified")
        customer_name = booking_data.get("name", "Not provided")
        customer_email = booking_data.get("email", "Not provided")
        customer_phone = booking_data.get("phone", "Not provided")
        special_instructions = booking_data.get("special_instructions", "None")

        # Create email body
        email_body = f"""
New Booking Request from Light Touch Errands Website

Customer Information:
- Name: {customer_name}
- Email: {customer_email}
- Phone: {customer_phone}

Service Details:
- Service Type: {service_type}
- Pickup Address: {pickup_address}
- Dropoff Address: {dropoff_address}
- Requested Date/Time: {date_time}

Special Instructions:
{special_instructions if special_instructions else "None provided"}

---
This is an automated notification from your Light Touch Errands booking system.
Please contact the customer at {customer_email} or {customer_phone} to confirm the booking.
"""

        # Create email message
        msg = MIMEMultipart()
        msg["From"] = SENDER_EMAIL
        msg["To"] = GAYLEEN_EMAIL
        msg["Subject"] = f"New Booking Request: {customer_name}"

        msg.attach(MIMEText(email_body, "plain"))

        # Attach uploaded file if it exists
        file_path = booking_data.get("file_path")
        logger.info(f"Checking for file attachment. File path: {file_path}")
        if file_path:
            try:
                with open(file_path, "rb") as attachment:
                    part = MIMEBase("application", "octet-stream")
                    part.set_payload(attachment.read())

                encoders.encode_base64(part)
                filename = Path(file_path).name
                part.add_header("Content-Disposition", f"attachment; filename= {filename}")
                msg.attach(part)
                logger.info(f"Attached file to booking email: {filename}")
            except Exception as e:
                logger.warning(f"Could not attach file to email: {e}")

        # Send email via SMTP
        with smtplib.SMTP(SMTP_SERVER, SMTP_PORT) as server:
            server.starttls()
            server.login(SMTP_USERNAME, SMTP_PASSWORD)
            server.send_message(msg)

        logger.info(f"Booking email sent to {GAYLEEN_EMAIL} for {customer_name}")
        return True

    except smtplib.SMTPAuthenticationError:
        logger.error("SMTP authentication failed - check email credentials")
        return False
    except smtplib.SMTPException as e:
        logger.error(f"SMTP error sending booking email: {e}")
        return False
    except Exception as e:
        logger.error(f"Unexpected error sending booking email: {e}", exc_info=True)
        return False

# ============================================================
# Configuration
# ============================================================

HOST = os.getenv("HOST", "127.0.0.1")
PORT = int(os.getenv("PORT", "8001"))

# Change this in production to your real frontend URL.
# Examples:
# http://localhost:8000
# https://yourclientwebsite.com
ALLOWED_ORIGIN = os.getenv(
    "ALLOWED_ORIGIN",
    "http://localhost:8000",
)

# Approximate center of Princeton, Texas.
PRINCETON_CENTER_LAT = 33.1801
PRINCETON_CENTER_LNG = -96.4980

# This restriction improves suggestions but does not replace
# the exact city/state validation performed after selection.
PRINCETON_SEARCH_RADIUS_METERS = 15_000.0

ALLOWED_CITY_NAMES = {
    "princeton",
}

ALLOWED_STATE_SHORT_NAME = "TX"
ALLOWED_STATE_LONG_NAME = "texas"
ALLOWED_COUNTRY_SHORT_NAME = "US"

# Google may classify a valid residential location using any
# of these types.
ACCEPTED_ADDRESS_RESULT_TYPES = {
    "street_address",
    "premise",
    "subpremise",
}

ACCEPTED_AUTOCOMPLETE_TYPES = {
    "street_address",
    "premise",
    "subpremise",
}

ACCEPTED_LOCATION_TYPES = {
    "ROOFTOP",
    "RANGE_INTERPOLATED",
}


# ============================================================
# Environment loading
# ============================================================

def load_env() -> None:
    """
    Load simple KEY=VALUE entries from a .env file beside this script.
    """
    env_file = Path(__file__).resolve().parent / ".env"

    if not env_file.exists():
        return

    with env_file.open("r", encoding="utf-8") as file:
        for raw_line in file:
            line = raw_line.strip()

            if not line or line.startswith("#") or "=" not in line:
                continue

            key, value = line.split("=", 1)

            key = key.strip()
            value = value.strip()

            # Support quoted values.
            if (
                len(value) >= 2
                and value[0] == value[-1]
                and value[0] in {"'", '"'}
            ):
                value = value[1:-1]

            if key:
                os.environ.setdefault(key, value)


load_env()

# Test mode configuration (disables email and database writes for load testing)
TEST_MODE = os.getenv("TEST_MODE", "").lower() == "true"
if TEST_MODE:
    logger.info("🧪 TEST MODE ENABLED - Email and database writes disabled")

# NOW read email configuration after .env is loaded
GAYLEEN_EMAIL = os.getenv("GAYLEEN_EMAIL", "gayleen@lighttoucherrands.com")
SMTP_SERVER = os.getenv("SMTP_SERVER", "smtp.gmail.com")
SMTP_PORT = int(os.getenv("SMTP_PORT", "587"))
SMTP_USERNAME = os.getenv("SMTP_USERNAME", "")
SMTP_PASSWORD = os.getenv("SMTP_PASSWORD", "")
SENDER_EMAIL = os.getenv("SENDER_EMAIL", SMTP_USERNAME)

GOOGLE_MAPS_API_KEY = os.getenv("GOOGLE_MAPS_API_KEY", "").strip()

if not GOOGLE_MAPS_API_KEY:
    raise SystemExit(
        "\nERROR: GOOGLE_MAPS_API_KEY was not found.\n"
        "Create a .env file beside this script containing:\n\n"
        "GOOGLE_MAPS_API_KEY=your_api_key_here\n"
    )


# ============================================================
# Google API helpers
# ============================================================

class GoogleAPIError(Exception):
    """Raised when Google returns an unsuccessful API response."""


def call_google_json(
    url: str,
    *,
    method: str = "GET",
    payload: Optional[dict[str, Any]] = None,
    headers: Optional[dict[str, str]] = None,
    timeout: float = 8.0,
) -> dict[str, Any]:
    """
    Send an HTTP request to Google and return parsed JSON.

    SSRF Protection: Only allows Google APIs (maps.googleapis.com, places.googleapis.com)
    """

    # Validate URL to prevent SSRF attacks - only allow Google APIs
    allowed_domains = ['maps.googleapis.com', 'places.googleapis.com']
    if not url.startswith('https://') or not any(domain in url for domain in allowed_domains):
        raise ValueError(f"Invalid URL - only Google APIs are allowed. URL: {url}")

    request_headers = {
        "Accept": "application/json",
    }

    if headers:
        request_headers.update(headers)

    request_body = None

    if payload is not None:
        request_body = json.dumps(payload).encode("utf-8")
        request_headers["Content-Type"] = "application/json"

    request = urllib.request.Request(
        url=url,
        data=request_body,
        headers=request_headers,
        method=method,
    )

    try:
        with urllib.request.urlopen(request, timeout=timeout) as response:
            response_text = response.read().decode("utf-8")
            return json.loads(response_text) if response_text else {}

    except urllib.error.HTTPError as error:
        error_text = error.read().decode("utf-8", errors="replace")

        try:
            error_json = json.loads(error_text)
            google_message = (
                error_json.get("error", {}).get("message")
                or error_json.get("error_message")
                or error_text
            )
        except json.JSONDecodeError:
            google_message = error_text or str(error)

        raise GoogleAPIError(
            f"Google API returned HTTP {error.code}: {google_message}"
        ) from error

    except urllib.error.URLError as error:
        raise GoogleAPIError(
            f"Could not connect to Google Maps API: {error.reason}"
        ) from error

    except json.JSONDecodeError as error:
        raise GoogleAPIError(
            "Google returned an invalid JSON response."
        ) from error


def get_component(
    address_components: list[dict[str, Any]],
    component_type: str,
    *,
    use_short_name: bool = False,
) -> Optional[str]:
    """
    Find an address component by Google component type.
    """

    field_name = "short_name" if use_short_name else "long_name"

    for component in address_components:
        component_types = component.get("types", [])

        if component_type in component_types:
            value = component.get(field_name)

            if isinstance(value, str) and value.strip():
                return value.strip()

    return None


def get_city(
    address_components: list[dict[str, Any]],
) -> Optional[str]:
    """
    Get the municipality/locality.

    locality is preferred, but Google occasionally represents a
    municipality using postal_town or an administrative level.
    """

    possible_city_types = (
        "locality",
        "postal_town",
        "administrative_area_level_3",
    )

    for component_type in possible_city_types:
        city = get_component(address_components, component_type)

        if city:
            return city

    return None


def is_princeton_address(
    address_components: list[dict[str, Any]],
) -> tuple[bool, dict[str, Optional[str]]]:
    """
    Validate city, state, and country from structured components.
    """

    city = get_city(address_components)

    state_short = get_component(
        address_components,
        "administrative_area_level_1",
        use_short_name=True,
    )

    state_long = get_component(
        address_components,
        "administrative_area_level_1",
    )

    country_short = get_component(
        address_components,
        "country",
        use_short_name=True,
    )

    postal_code = get_component(
        address_components,
        "postal_code",
    )

    street_number = get_component(
        address_components,
        "street_number",
    )

    route = get_component(
        address_components,
        "route",
    )

    city_is_valid = (
        isinstance(city, str)
        and city.casefold() in ALLOWED_CITY_NAMES
    )

    state_is_valid = (
        state_short == ALLOWED_STATE_SHORT_NAME
        or (
            isinstance(state_long, str)
            and state_long.casefold() == ALLOWED_STATE_LONG_NAME
        )
    )

    country_is_valid = country_short == ALLOWED_COUNTRY_SHORT_NAME

    details = {
        "city": city,
        "state": state_short or state_long,
        "zip": postal_code,
        "street_number": street_number,
        "route": route,
        "country": country_short,
    }

    return (
        city_is_valid and state_is_valid and country_is_valid,
        details,
    )


# ============================================================
# HTTP handler
# ============================================================

class AddressHandler(BaseHTTPRequestHandler):
    server_version = "PrincetonAddressServer/2.0"

    def send_json(
        self,
        status_code: int,
        payload: dict[str, Any],
    ) -> None:
        """
        Send one correctly formed JSON response.
        """

        encoded_payload = json.dumps(
            payload,
            ensure_ascii=False,
        ).encode("utf-8")

        self.send_response(status_code)
        self.send_header(
            "Content-Type",
            "application/json; charset=utf-8",
        )
        self.send_header(
            "Content-Length",
            str(len(encoded_payload)),
        )
        # Allow requests from localhost during development
        origin = self.headers.get("Origin", "*")
        if "localhost" in origin or "127.0.0.1" in origin:
            self.send_header("Access-Control-Allow-Origin", origin)
        else:
            self.send_header(
                "Access-Control-Allow-Origin",
                ALLOWED_ORIGIN,
            )
        self.send_header(
            "Access-Control-Allow-Methods",
            "POST, OPTIONS",
        )
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type",
        )
        self.send_header(
            "Vary",
            "Origin",
        )
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self'; connect-src 'self' https://maps.googleapis.com https://maps.gstatic.com; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-XSS-Protection", "1; mode=block")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.end_headers()
        self.wfile.write(encoded_payload)

    def read_json_body(self) -> dict[str, Any]:
        """
        Read and validate a JSON request body.
        """

        content_type = self.headers.get("Content-Type", "")

        if "application/json" not in content_type.lower():
            raise ValueError(
                "Content-Type must be application/json."
            )

        content_length_header = self.headers.get("Content-Length")

        if not content_length_header:
            raise ValueError("Request body is required.")

        try:
            content_length = int(content_length_header)
        except ValueError as error:
            raise ValueError("Invalid Content-Length header.") from error

        # Prevent unexpectedly large request bodies.
        if content_length <= 0 or content_length > 20_000:
            raise ValueError("Invalid request body size.")

        raw_body = self.rfile.read(content_length)

        try:
            parsed_body = json.loads(raw_body.decode("utf-8"))
        except (UnicodeDecodeError, json.JSONDecodeError) as error:
            raise ValueError("Request body must contain valid JSON.") from error

        if not isinstance(parsed_body, dict):
            raise ValueError("JSON request body must be an object.")

        return parsed_body

    def do_OPTIONS(self) -> None:
        self.send_response(204)
        # Allow requests from localhost during development
        origin = self.headers.get("Origin", "*")
        if "localhost" in origin or "127.0.0.1" in origin:
            self.send_header("Access-Control-Allow-Origin", origin)
        else:
            self.send_header("Access-Control-Allow-Origin", ALLOWED_ORIGIN)
        self.send_header(
            "Access-Control-Allow-Methods",
            "GET, POST, OPTIONS",
        )
        self.send_header(
            "Access-Control-Allow-Headers",
            "Content-Type",
        )
        self.send_header(
            "Access-Control-Max-Age",
            "86400",
        )
        self.send_header(
            "Vary",
            "Origin",
        )
        self.end_headers()

    def do_GET(self) -> None:
        path = urlparse(self.path).path
        client_ip = self.client_address[0]

        try:
            if path == "/health":
                self.send_json(
                    200,
                    {
                        "ok": True,
                        "service": "Princeton address validation",
                    },
                )
                logger.info(f"Health check from {client_ip}")
                return

            if path == "/get-config":
                self.send_json(
                    200,
                    {
                        "bookings_enabled": SYSTEM_CONFIG.get("bookings_enabled", True),
                        "maintenance_message": SYSTEM_CONFIG.get("maintenance_message", ""),
                    },
                )
                logger.info(f"Config requested from {client_ip}")
                return

            self.send_json(
                404,
                {
                    "error": "Endpoint not found.",
                },
            )
            logger.warning(f"404 Not Found: {path} from {client_ip}")

        except Exception as error:
            logger.error(f"Unexpected error in do_GET for {path}: {error}", exc_info=True)
            self.send_json(
                500,
                {
                    "error": "An unexpected server error occurred.",
                },
            )

    def do_POST(self) -> None:
        path = urlparse(self.path).path
        client_ip = self.client_address[0]

        try:
            # Check rate limiting based on endpoint
            if path == "/suggest":
                if not rate_limiter_suggest.is_allowed(client_ip):
                    logger.warning(f"Rate limit exceeded for /suggest from {client_ip}")
                    self.send_json(
                        429,
                        {
                            "valid": False,
                            "error": "Too many requests. Please try again later.",
                        },
                    )
                    return

            elif path == "/geocode":
                if not rate_limiter_geocode.is_allowed(client_ip):
                    logger.warning(f"Rate limit exceeded for /geocode from {client_ip}")
                    self.send_json(
                        429,
                        {
                            "valid": False,
                            "error": "Too many requests. Please try again later.",
                        },
                    )
                    return

            elif path == "/book":
                if not rate_limiter_book.is_allowed(client_ip):
                    logger.warning(f"Rate limit exceeded for /book from {client_ip}")
                    self.send_json(
                        429,
                        {
                            "error": "Too many requests. Please try again later.",
                        },
                    )
                    return

            # Handle /book endpoint with file upload (multipart/form-data)
            if path == "/book":
                content_type = self.headers.get("Content-Type", "")
                logger.info(f"/book request Content-Type: {content_type}")
                if "multipart/form-data" in content_type:
                    logger.info("Handling /book with multipart/form-data")
                    self.handle_booking_with_file(client_ip)
                    return

            data = self.read_json_body()
            logger.info(f"POST {path} from {client_ip}")

            if path == "/suggest":
                self.handle_suggestions(data)
                return

            if path == "/geocode":
                self.handle_geocode(data)
                return

            if path == "/book":
                self.handle_booking(data, client_ip)
                return

            if path == "/update-booking-status":
                # ADMIN ENDPOINT - Check IP whitelist
                if not is_ip_whitelisted(client_ip, ADMIN_WHITELIST):
                    logger.warning(f"SECURITY: Unauthorized admin access attempt from {client_ip}")
                    self.send_json(403, {"error": "Forbidden - Access denied"})
                    return
                self.handle_update_booking_status(data, client_ip)
                return

            if path == "/get-booked-times":
                self.handle_get_booked_times(data, client_ip)
                return

            if path == "/upload-file":
                self.handle_file_upload(data, client_ip)
                return

            if path == "/toggle-bookings":
                self.handle_toggle_bookings(data, client_ip)
                return

            if path == "/update-maintenance-message":
                self.handle_update_maintenance_message(data, client_ip)
                return

            self.send_json(
                404,
                {
                    "error": "Endpoint not found.",
                },
            )
            logger.warning(f"404 Not Found: {path} from {client_ip}")

        except ValueError as error:
            logger.warning(f"Invalid input for {path} from {client_ip}: {error}")
            self.send_json(
                400,
                {
                    "valid": False,
                    "error": "Invalid request data provided.",
                },
            )

        except GoogleAPIError as error:
            logger.error(f"Google API error for {path} from {client_ip}: {error}", exc_info=True)
            self.send_json(
                502,
                {
                    "valid": False,
                    "error": "Address validation service temporarily unavailable.",
                },
            )

        except Exception as error:
            logger.error(f"Unexpected error in do_POST for {path} from {client_ip}: {error}", exc_info=True)
            self.send_json(
                500,
                {
                    "valid": False,
                    "error": "An unexpected server error occurred.",
                },
            )

    def handle_suggestions(
        self,
        data: dict[str, Any],
    ) -> None:
        """
        Return house/street-level predictions near Princeton.

        Autocomplete is geographically restricted for relevance.
        The selected result must still pass /geocode validation.
        """

        # Validate request using Pydantic
        try:
            request = SuggestionRequest(**data)
            query = request.query
        except Exception as e:
            raise ValueError(f"Invalid suggestion request: {str(e)}")

        # Waiting for at least 3 characters reduces unnecessary calls.
        if len(query) < 3:
            self.send_json(
                200,
                {
                    "suggestions": [],
                },
            )
            return

        # Adding the target municipality makes street-number searches
        # such as "123 Main" much more relevant.
        query_lower = query.casefold()

        if "princeton" not in query_lower:
            autocomplete_input = f"{query}, Princeton, TX"
        else:
            autocomplete_input = query

        request_payload = {
            "input": autocomplete_input,
            "includedRegionCodes": ["us"],
            "languageCode": "en",
            "regionCode": "us",
            "includeQueryPredictions": False,
            "locationRestriction": {
                "circle": {
                    "center": {
                        "latitude": PRINCETON_CENTER_LAT,
                        "longitude": PRINCETON_CENTER_LNG,
                    },
                    "radius": PRINCETON_SEARCH_RADIUS_METERS,
                }
            },
        }

        result = call_google_json(
            "https://places.googleapis.com/v1/places:autocomplete",
            method="POST",
            payload=request_payload,
            headers={
                "X-Goog-Api-Key": GOOGLE_MAPS_API_KEY,
                "X-Goog-FieldMask": (
                    "suggestions.placePrediction.placeId,"
                    "suggestions.placePrediction.text.text,"
                    "suggestions.placePrediction.structuredFormat.mainText.text,"
                    "suggestions.placePrediction.structuredFormat.secondaryText.text,"
                    "suggestions.placePrediction.types"
                ),
            },
        )

        suggestions: list[dict[str, Any]] = []

        for suggestion in result.get("suggestions", []):
            prediction = suggestion.get("placePrediction")

            if not isinstance(prediction, dict):
                continue

            prediction_types = set(prediction.get("types", []))

            # Remove cities, businesses, routes without a house-level
            # or premises-level address classification.
            if not prediction_types.intersection(
                ACCEPTED_AUTOCOMPLETE_TYPES
            ):
                continue

            place_id = prediction.get("placeId")
            text = prediction.get("text", {}).get("text", "")

            structured_format = prediction.get(
                "structuredFormat",
                {},
            )

            main_text = structured_format.get(
                "mainText",
                {},
            ).get("text", "")

            secondary_text = structured_format.get(
                "secondaryText",
                {},
            ).get("text", "")

            if not place_id or not text:
                continue

            suggestions.append(
                {
                    "text": text,
                    "main_text": main_text,
                    "secondary_text": secondary_text,
                    "place_id": place_id,
                    "types": sorted(prediction_types),
                }
            )

        self.send_json(
            200,
            {
                "suggestions": suggestions[:10],
            },
        )

    def handle_geocode(
        self,
        data: dict[str, Any],
    ) -> None:
        """
        Validate a selected prediction or manually entered address.

        Prefer place_id because it identifies the exact prediction
        selected by the user.
        """

        # Validate request using Pydantic
        try:
            request = GeocodeRequest(**data)
            request.check_has_required()
            place_id = request.place_id or ""
            address = request.address or ""
        except ValueError as e:
            raise ValueError(f"Invalid geocode request: {str(e)}")
        except Exception as e:
            raise ValueError(f"Invalid geocode request: {str(e)}")

        query_parameters: dict[str, str] = {
            "key": GOOGLE_MAPS_API_KEY,
            "language": "en",
            "region": "us",
        }

        if place_id:
            query_parameters["place_id"] = place_id
        else:
            # component restrictions influence geocoding, but final
            # structured validation is still required.
            query_parameters["address"] = address
            query_parameters["components"] = (
                "locality:Princeton"
                "|administrative_area:TX"
                "|country:US"
            )

            # Bias manual-address geocoding toward Princeton.
            query_parameters["bounds"] = (
                "33.08,-96.61|33.29,-96.38"
            )

        geocoding_url = (
            "https://maps.googleapis.com/maps/api/geocode/json?"
            + urllib.parse.urlencode(
                query_parameters,
                safe="|,",
            )
        )

        result = call_google_json(geocoding_url)

        google_status = result.get("status")

        if google_status == "ZERO_RESULTS":
            self.send_json(
                422,
                {
                    "valid": False,
                    "error": (
                        "Address not found. Select a complete Princeton "
                        "street address from the suggestions."
                    ),
                },
            )
            return

        if google_status != "OK":
            error_message = result.get(
                "error_message",
                f"Google Geocoding returned {google_status}.",
            )

            raise GoogleAPIError(error_message)

        geocoded_results = result.get("results", [])

        if not geocoded_results:
            self.send_json(
                422,
                {
                    "valid": False,
                    "error": "No address result was returned.",
                },
            )
            return

        # Find the first actual street/premise result instead of blindly
        # accepting the first city, ZIP, route, or approximate result.
        selected_result: Optional[dict[str, Any]] = None

        for candidate in geocoded_results:
            candidate_types = set(candidate.get("types", []))

            if candidate_types.intersection(
                ACCEPTED_ADDRESS_RESULT_TYPES
            ):
                selected_result = candidate
                break

        if selected_result is None:
            self.send_json(
                422,
                {
                    "valid": False,
                    "error": (
                        "Enter a complete house-level address, including "
                        "the street number and street name."
                    ),
                },
            )
            return

        components = selected_result.get(
            "address_components",
            [],
        )

        in_princeton, component_details = is_princeton_address(
            components
        )

        if not in_princeton:
            self.send_json(
                422,
                {
                    "valid": False,
                    "error": (
                        "The selected address must be located in "
                        "Princeton, Texas."
                    ),
                    "detected": {
                        "city": component_details["city"],
                        "state": component_details["state"],
                        "zip": component_details["zip"],
                    },
                },
            )
            return

        street_number = component_details["street_number"]
        route = component_details["route"]

        if not street_number or not route:
            self.send_json(
                422,
                {
                    "valid": False,
                    "error": (
                        "Enter a complete house-level address with a "
                        "street number and street name."
                    ),
                },
            )
            return

        if selected_result.get("partial_match") is True:
            self.send_json(
                422,
                {
                    "valid": False,
                    "error": (
                        "Google could only partially match this address. "
                        "Please select the exact address from the suggestions."
                    ),
                },
            )
            return

        geometry = selected_result.get("geometry", {})
        location = geometry.get("location", {})
        location_type = geometry.get("location_type")

        if location_type not in ACCEPTED_LOCATION_TYPES:
            self.send_json(
                422,
                {
                    "valid": False,
                    "error": (
                        "Google could not verify this address at "
                        "house-level accuracy."
                    ),
                    "location_type": location_type,
                },
            )
            return

        latitude = location.get("lat")
        longitude = location.get("lng")

        if latitude is None or longitude is None:
            raise GoogleAPIError(
                "Google did not return coordinates for the address."
            )

        self.send_json(
            200,
            {
                "valid": True,
                "address": selected_result.get(
                    "formatted_address",
                    "",
                ),
                "place_id": selected_result.get(
                    "place_id",
                    place_id,
                ),
                "street_number": street_number,
                "route": route,
                "city": component_details["city"],
                "state": component_details["state"],
                "zip": component_details["zip"],
                "country": component_details["country"],
                "latitude": latitude,
                "longitude": longitude,
                "location_type": location_type,
            },
        )

    def handle_booking_with_file(self, client_ip: str) -> None:
        """Handle booking with file upload (multipart/form-data)."""
        try:
            import cgi
            form = cgi.FieldStorage(
                fp=self.rfile,
                headers=self.headers,
                environ={
                    'REQUEST_METHOD': 'POST',
                    'CONTENT_TYPE': self.headers['Content-Type'],
                }
            )

            # Extract form fields
            data = {
                'name': form.getvalue('name', ''),
                'email': form.getvalue('email', ''),
                'phone': form.getvalue('phone', ''),
                'service': form.getvalue('service', ''),
                'pickup_address': form.getvalue('pickup_address', ''),
                'dropoff_address': form.getvalue('dropoff_address', ''),
                'date_time': form.getvalue('date_time', ''),
                'special_instructions': form.getvalue('special_instructions', ''),
            }

            # Handle file upload
            if 'payment_proof' in form:
                file_field = form['payment_proof']
                if hasattr(file_field, 'filename') and file_field.filename:
                    file_content = file_field.file.read()

                    # Validate and save file
                    success, file_path, message = save_uploaded_file(
                        file_content,
                        file_field.filename,
                        0  # booking_id will be set later
                    )

                    if success:
                        data['file_path'] = file_path
                        logger.info(f"File uploaded successfully: {file_field.filename}")
                    else:
                        logger.warning(f"File upload failed: {message}")

            # Now handle the booking with file data
            self.handle_booking(data, client_ip)

        except Exception as e:
            logger.error(f"Error handling booking with file from {client_ip}: {e}", exc_info=True)
            self.send_json(
                400,
                {
                    "success": False,
                    "error": "Failed to process booking with file upload.",
                },
            )

    def handle_booking(
        self,
        data: dict[str, Any],
        client_ip: str,
    ) -> None:
        """
        Process a booking request: save to secure database and send email to Gayleen.
        """
        try:
            # Validate request using Pydantic
            try:
                request = BookingRequest(**data)
            except Exception as e:
                # Extract validation error messages
                error_msg = str(e)
                raise ValueError(f"Booking validation failed: {error_msg}")

            # Check if bookings are currently enabled
            if not SYSTEM_CONFIG.get("bookings_enabled", True):
                logger.warning(f"Booking rejected: bookings currently disabled for {request.name}")
                self.send_json(
                    503,
                    {
                        "success": False,
                        "message": SYSTEM_CONFIG.get("maintenance_message", "Bookings are currently unavailable. Please try again later."),
                    },
                )
                return

            # Log booking attempt
            logger.info(f"Booking received from {request.name} ({client_ip})")

            # Convert validated request back to dict
            booking_dict = request.dict()

            # Add file_path if it was provided (from file upload)
            if "file_path" in data:
                booking_dict["file_path"] = data["file_path"]
                logger.info(f"Added file_path to booking: {data['file_path']}")

            # Save to database with encryption (skip in TEST_MODE)
            try:
                if TEST_MODE:
                    booking_id = 999999  # Mock ID for testing
                    logger.info(f"[TEST MODE] Booking {booking_id} skipped database save for {request.name}")
                else:
                    booking_id = create_booking(booking_dict)
                    logger.info(f"Booking {booking_id} saved to secure database for {request.name}")
            except Exception as e:
                logger.error(f"Database save error for booking from {client_ip}: {e}", exc_info=True)
                raise ValueError("Failed to save booking - please try again")

            # Send email notification to Gayleen
            email_sent = send_booking_email(booking_dict)
            audit_logger = get_audit_logger()

            if email_sent:
                self.send_json(
                    200,
                    {
                        "success": True,
                        "message": "Booking submitted successfully. Gayleen will contact you shortly to confirm.",
                    },
                )
                logger.info(f"Booking {booking_id} confirmed and emailed for {request.name}")
                audit_logger.log_booking_created(booking_id, request.email, "standard", client_ip)
            else:
                # Email failed but booking data is safely saved in database
                logger.warning(f"Booking {booking_id} saved but email notification failed for {request.name}")
                self.send_json(
                    200,
                    {
                        "success": True,
                        "message": "Booking submitted. We'll contact you shortly to confirm.",
                    },
                )
                audit_logger.log_booking_created(booking_id, request.email, "standard", client_ip)

        except ValueError as error:
            logger.warning(f"Booking validation error from {client_ip}: {error}")
            audit_logger = get_audit_logger()
            audit_logger.log_error(str(error), "booking_validation", "/book", client_ip)
            self.send_json(
                400,
                {
                    "success": False,
                    "error": str(error),
                },
            )
        except Exception as error:
            logger.error(f"Unexpected error processing booking from {client_ip}: {error}", exc_info=True)
            self.send_json(
                500,
                {
                    "success": False,
                    "error": "An error occurred processing your booking. Please try again.",
                },
            )

    def handle_update_booking_status(
        self,
        data: dict[str, Any],
        client_ip: str,
    ) -> None:
        """
        Update a booking's status (from admin dashboard).
        """
        try:
            booking_id = data.get("booking_id")
            new_status = data.get("status", "").lower()

            if not booking_id or not new_status:
                raise ValueError("Missing booking_id or status")

            valid_statuses = ["pending", "confirmed", "completed", "cancelled"]
            if new_status not in valid_statuses:
                raise ValueError(f"Invalid status: {new_status}")

            # Update database
            success = update_booking_status(
                booking_id=booking_id,
                new_status=new_status,
                admin_id=None,  # Could add admin user tracking later
                notes=f"Status updated by admin"
            )

            if success:
                logger.info(f"Booking {booking_id} status updated to {new_status} from {client_ip}")
                # Audit log
                audit_logger = get_audit_logger()
                audit_logger.log_booking_status_change(
                    booking_id=booking_id,
                    old_status="pending",  # Would need to fetch from DB for actual old status
                    new_status=new_status,
                    ip_address=client_ip
                )
                self.send_json(
                    200,
                    {
                        "success": True,
                        "message": f"Booking status updated to {new_status}",
                    },
                )
            else:
                logger.warning(f"Failed to update booking {booking_id} from {client_ip}")
                self.send_json(
                    400,
                    {
                        "success": False,
                        "error": "Booking not found",
                    },
                )

        except ValueError as error:
            logger.warning(f"Status update error from {client_ip}: {error}")
            audit_logger = get_audit_logger()
            audit_logger.log_error(str(error), "booking_status_update", "/update-booking-status", client_ip)
            self.send_json(
                400,
                {
                    "success": False,
                    "error": str(error),
                },
            )
        except Exception as error:
            logger.error(f"Unexpected error updating booking from {client_ip}: {error}", exc_info=True)
            self.send_json(
                500,
                {
                    "success": False,
                    "error": "An error occurred updating the booking",
                },
            )

    def handle_get_booked_times(
        self,
        data: dict[str, Any],
        client_ip: str,
    ) -> None:
        """
        Get booked time slots for a specific date.
        """
        try:
            from database import get_db

            requested_date = data.get("date", "")

            if not requested_date:
                raise ValueError("Date is required")

            # Query database for bookings on this date
            conn = get_db()
            cursor = conn.cursor()

            cursor.execute("""
                SELECT requested_date_time FROM bookings
                WHERE status != 'cancelled'
                AND DATE(requested_date_time) = ?
            """, (requested_date,))

            booked_times = []
            for row in cursor.fetchall():
                date_time = row[0]
                if date_time:
                    # Extract just the time part (e.g., "2:00 PM" from "2024-08-10 2:00 PM")
                    time_part = date_time.split()[-2:]  # Gets ["2:00", "PM"]
                    if len(time_part) == 2:
                        time_str = " ".join(time_part)
                        booked_times.append(time_str)

            conn.close()

            self.send_json(
                200,
                {
                    "success": True,
                    "booked_times": list(set(booked_times)),  # Remove duplicates
                },
            )

        except ValueError as error:
            logger.warning(f"Get booked times error from {client_ip}: {error}")
            self.send_json(
                400,
                {
                    "success": False,
                    "error": str(error),
                },
            )
        except Exception as error:
            logger.error(f"Unexpected error getting booked times from {client_ip}: {error}", exc_info=True)
            self.send_json(
                500,
                {
                    "success": False,
                    "error": "An error occurred",
                },
            )

    def handle_file_upload(
        self,
        data: dict[str, Any],
        client_ip: str,
    ) -> None:
        """
        Handle secure file upload for booking payment proofs.
        Expects base64-encoded file data.
        """
        try:
            import base64

            booking_id = data.get("booking_id")
            filename = data.get("filename", "payment_proof")
            file_data_b64 = data.get("file_data", "")

            if not booking_id or not file_data_b64:
                raise ValueError("Missing booking_id or file_data")

            # Decode base64 file
            try:
                file_bytes = base64.b64decode(file_data_b64)
            except Exception as e:
                raise ValueError(f"Invalid file encoding: {e}")

            # Save file securely
            success, file_path, message = save_uploaded_file(
                file_bytes=file_bytes,
                original_filename=filename,
                booking_id=booking_id
            )

            if success:
                logger.info(f"File uploaded for booking {booking_id} from {client_ip}")
                self.send_json(
                    200,
                    {
                        "success": True,
                        "message": message,
                        "file_path": file_path,
                    },
                )
            else:
                logger.warning(f"File upload rejected for booking {booking_id}: {message}")
                self.send_json(
                    400,
                    {
                        "success": False,
                        "error": message,
                    },
                )

        except ValueError as error:
            logger.warning(f"File upload error from {client_ip}: {error}")
            self.send_json(
                400,
                {
                    "success": False,
                    "error": str(error),
                },
            )
        except Exception as error:
            logger.error(f"Unexpected error uploading file from {client_ip}: {error}", exc_info=True)
            self.send_json(
                500,
                {
                    "success": False,
                    "error": "An error occurred uploading the file",
                },
            )

    def handle_toggle_bookings(
        self,
        data: dict[str, Any],
        client_ip: str,
    ) -> None:
        """
        Admin endpoint to toggle bookings on/off.
        Requires admin password authentication.
        """
        try:
            password = data.get("password", "")
            audit_logger = get_audit_logger()

            # Verify admin password
            if not self.verify_admin_password(password):
                logger.warning(f"Unauthorized toggle bookings attempt from {client_ip}")
                audit_logger.log_unauthorized_access("toggle_bookings", client_ip)
                self.send_json(
                    401,
                    {
                        "success": False,
                        "error": "Unauthorized",
                    },
                )
                return

            # Toggle bookings status
            old_status = SYSTEM_CONFIG.get("bookings_enabled", True)
            new_status = not old_status
            SYSTEM_CONFIG["bookings_enabled"] = new_status

            if save_config(SYSTEM_CONFIG):
                logger.info(f"Bookings toggled to {new_status} by admin from {client_ip}")
                audit_logger.log_config_change("bookings_enabled", old_status, new_status, client_ip)
                self.send_json(
                    200,
                    {
                        "success": True,
                        "message": f"Bookings are now {'ENABLED' if new_status else 'DISABLED'}",
                        "bookings_enabled": new_status,
                    },
                )
            else:
                raise ValueError("Failed to save config")

        except ValueError as error:
            logger.warning(f"Toggle bookings error from {client_ip}: {error}")
            self.send_json(
                400,
                {
                    "success": False,
                    "error": str(error),
                },
            )
        except Exception as error:
            logger.error(f"Unexpected error toggling bookings from {client_ip}: {error}", exc_info=True)
            self.send_json(
                500,
                {
                    "success": False,
                    "error": "An error occurred",
                },
            )

    def handle_update_maintenance_message(
        self,
        data: dict[str, Any],
        client_ip: str,
    ) -> None:
        """
        Admin endpoint to update maintenance message.
        Requires admin password authentication.
        """
        try:
            password = data.get("password", "")
            message = data.get("message", "")
            audit_logger = get_audit_logger()

            # Verify admin password
            if not self.verify_admin_password(password):
                logger.warning(f"Unauthorized update message attempt from {client_ip}")
                audit_logger.log_unauthorized_access("update_maintenance_message", client_ip)
                self.send_json(
                    401,
                    {
                        "success": False,
                        "error": "Unauthorized",
                    },
                )
                return

            if not message:
                raise ValueError("Message cannot be empty")

            # Update message
            old_message = SYSTEM_CONFIG.get("maintenance_message", "")
            SYSTEM_CONFIG["maintenance_message"] = message

            if save_config(SYSTEM_CONFIG):
                logger.info(f"Maintenance message updated by admin from {client_ip}")
                audit_logger.log_config_change("maintenance_message", old_message, message, client_ip)
                self.send_json(
                    200,
                    {
                        "success": True,
                        "message": "Maintenance message updated",
                        "maintenance_message": message,
                    },
                )
            else:
                raise ValueError("Failed to save config")

        except ValueError as error:
            logger.warning(f"Update message error from {client_ip}: {error}")
            self.send_json(
                400,
                {
                    "success": False,
                    "error": str(error),
                },
            )
        except Exception as error:
            logger.error(f"Unexpected error updating message from {client_ip}: {error}", exc_info=True)
            self.send_json(
                500,
                {
                    "success": False,
                    "error": "An error occurred",
                },
            )

    def verify_admin_password(self, password: str) -> bool:
        """Verify admin password (uses same logic as admin dashboard)."""
        import hashlib
        admin_hash = os.getenv("ADMIN_PASSWORD_HASH", "").strip()
        if not admin_hash:
            logger.error("ADMIN_PASSWORD_HASH environment variable not set")
            return False
        return hashlib.sha256(password.encode()).hexdigest() == admin_hash

    def log_message(
        self,
        format_string: str,
        *args: Any,
    ) -> None:
        """
        Keep useful request logs without the default hostname lookup.
        Log to both logger and stdout for real-time visibility.
        """
        message = (
            f"{self.command} {self.path} - "
            f"{format_string % args}"
        )
        print(message)
        logger.info(message)


# ============================================================
# Start server
# ============================================================

def main() -> None:
    # Initialize secure SQLite database
    try:
        init_database()
        logger.info("SQLite database initialized with encryption")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}", exc_info=True)
        raise

    server = ThreadingHTTPServer(
        (HOST, PORT),
        AddressHandler,
    )

    startup_message = (
        f"\n{'='*60}\n"
        f"Princeton address server is running\n"
        f"API:      http://{HOST}:{PORT}\n"
        f"Health:   http://{HOST}:{PORT}/health\n"
        f"Frontend: {ALLOWED_ORIGIN}\n"
        f"Google API key loaded successfully\n"
        f"Database:  data/bookings.db (encrypted)\n"
        f"Logs:     {LOG_DIR}\n"
        f"Rate Limits:\n"
        f"  - /suggest:  50 requests/minute\n"
        f"  - /geocode:  50 requests/minute\n"
        f"  - /book:     20 requests/minute\n"
        f"{'='*60}\n"
    )
    print(startup_message)
    logger.info("Server started successfully")
    logger.info(f"API listening on http://{HOST}:{PORT}")
    logger.info(f"Frontend origin: {ALLOWED_ORIGIN}")
    logger.info("Booking data is being securely stored with encryption")

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        logger.info("Server shutdown initiated by user")
        print("\nStopping server...")
    except Exception as error:
        logger.error(f"Server error: {error}", exc_info=True)
        raise
    finally:
        server.server_close()
        logger.info("Server closed")


if __name__ == "__main__":
    main()