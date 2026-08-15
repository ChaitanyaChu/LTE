#!/usr/bin/env python3
"""
Improved Admin Dashboard - Matches website theme with charts and graphs.
"""

import os
import json
import hashlib
import secrets
import html
from pathlib import Path
from datetime import datetime, timedelta
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse
from typing import Any, Optional

from database import get_all_bookings, get_booking_by_id, get_booking_statistics, update_booking_status

# ============================================================
# Admin Configuration
# ============================================================

ADMIN_PASSWORD_HASH_FILE = Path("data/.admin_password")
SESSION_DIR = Path("data/.sessions")
SESSION_DIR.mkdir(exist_ok=True, parents=True)

HOST = os.getenv("ADMIN_HOST", "127.0.0.1")
PORT = int(os.getenv("ADMIN_PORT", "8002"))


def setup_admin_password() -> str:
    """Create or load admin password."""
    if ADMIN_PASSWORD_HASH_FILE.exists():
        with open(ADMIN_PASSWORD_HASH_FILE, "r") as f:
            return f.read().strip()
    else:
        password = secrets.token_urlsafe(16)
        password_hash = hashlib.sha256(password.encode()).hexdigest()
        with open(ADMIN_PASSWORD_HASH_FILE, "w") as f:
            f.write(password_hash)
        os.chmod(ADMIN_PASSWORD_HASH_FILE, 0o600)
        print(f"\n{'='*60}")
        print("Admin Password Generated (SAVE THIS SECURELY):")
        print(f"Password: {password}")
        print(f"Access admin at: http://{HOST}:{PORT}")
        print(f"{'='*60}\n")
        return password_hash


def verify_password(provided_password: str) -> bool:
    """Verify the provided password."""
    if not ADMIN_PASSWORD_HASH_FILE.exists():
        return False
    with open(ADMIN_PASSWORD_HASH_FILE, "r") as f:
        stored_hash = f.read().strip()
    provided_hash = hashlib.sha256(provided_password.encode()).hexdigest()
    return provided_hash == stored_hash


def create_session(password: str) -> Optional[str]:
    """Create a session token if password is correct."""
    if not verify_password(password):
        return None
    token = secrets.token_urlsafe(32)
    expires_at = datetime.now() + timedelta(hours=8)
    session_file = SESSION_DIR / f"{token}.json"
    with open(session_file, "w") as f:
        json.dump({
            "created_at": datetime.now().isoformat(),
            "expires_at": expires_at.isoformat(),
        }, f)
    os.chmod(session_file, 0o600)
    return token


def verify_session(token: str) -> bool:
    """Verify a session token."""
    if not token:
        return False
    session_file = SESSION_DIR / f"{token}.json"
    if not session_file.exists():
        return False
    try:
        with open(session_file, "r") as f:
            session_data = json.load(f)
        expires_at = datetime.fromisoformat(session_data["expires_at"])
        if datetime.now() > expires_at:
            session_file.unlink()
            return False
        return True
    except:
        return False


def generate_html(content: str) -> str:
    """Generate complete HTML page with website theme."""
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Light Touch Errands - Admin Dashboard</title>
    <link href="https://fonts.googleapis.com/css2?family=DM+Sans:wght@300;400;500;600&display=swap" rel="stylesheet">
    <script src="https://cdn.jsdelivr.net/npm/chart.js@3.9.1/dist/chart.min.js"></script>
    <style>
        * {{ margin: 0; padding: 0; box-sizing: border-box; }}

        body {{
            font-family: 'DM Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            background: linear-gradient(135deg, #0047AB 0%, #003D7A 100%);
            color: #003D7A;
            line-height: 1.6;
            min-height: 100vh;
            padding: 20px;
        }}

        .container {{
            max-width: 1400px;
            margin: 0 auto;
        }}

        header {{
            background: #F5F0E8;
            padding: 30px 40px;
            border-radius: 12px;
            margin-bottom: 30px;
            box-shadow: 0 8px 24px rgba(0, 71, 171, 0.15);
            display: flex;
            justify-content: space-between;
            align-items: center;
            border-bottom: 4px solid #0047AB;
        }}

        header h1 {{
            color: #003D7A;
            font-size: 2rem;
            margin: 0;
            font-family: 'DM Sans', sans-serif;
            font-weight: 600;
        }}

        header .logout {{
            background: linear-gradient(135deg, #0047AB 0%, #003D7A 100%);
            color: white;
            border: none;
            padding: 12px 24px;
            border-radius: 6px;
            cursor: pointer;
            font-weight: 600;
            text-decoration: none;
        }}

        header .logout:hover {{
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0, 71, 171, 0.3);
        }}

        .dashboard {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}

        .stat-card {{
            background: #F5F0E8;
            padding: 24px;
            border-radius: 12px;
            box-shadow: 0 4px 15px rgba(0, 71, 171, 0.1);
            border-left: 4px solid #0047AB;
        }}

        .stat-card h3 {{
            color: #003D7A;
            font-size: 0.85rem;
            text-transform: uppercase;
            letter-spacing: 1px;
            margin-bottom: 12px;
            opacity: 0.8;
            font-family: 'DM Sans', sans-serif;
            font-weight: 500;
        }}

        .stat-value {{
            font-size: 2.5rem;
            color: #0047AB;
            font-weight: 700;
            font-family: 'DM Sans', sans-serif;
        }}

        .stat-card.pending {{ border-left-color: #FFC107; }}
        .stat-card.confirmed {{ border-left-color: #28a745; }}
        .stat-card.completed {{ border-left-color: #0047AB; }}

        .charts-grid {{
            display: grid;
            grid-template-columns: repeat(auto-fit, minmax(400px, 1fr));
            gap: 20px;
            margin-bottom: 30px;
        }}

        .chart-container {{
            background: #F5F0E8;
            padding: 24px;
            border-radius: 12px;
            box-shadow: 0 4px 15px rgba(0, 71, 171, 0.1);
        }}

        .chart-container h2 {{
            color: #003D7A;
            margin-bottom: 20px;
            font-size: 1.2rem;
            font-family: 'DM Sans', sans-serif;
            font-weight: 600;
        }}

        canvas {{
            max-height: 300px;
        }}

        .control-panel {{
            background: #F5F0E8;
            padding: 30px;
            border-radius: 12px;
            margin-bottom: 30px;
            box-shadow: 0 4px 15px rgba(0, 71, 171, 0.1);
            border-top: 4px solid #0047AB;
        }}

        .control-panel h2 {{
            color: #003D7A;
            margin-bottom: 24px;
            font-size: 1.3rem;
            font-family: 'DM Sans', sans-serif;
            font-weight: 600;
        }}

        .control-section {{
            margin-bottom: 24px;
            padding-bottom: 24px;
            border-bottom: 1px solid #e0e0e0;
        }}

        .control-section:last-child {{
            border-bottom: none;
            margin-bottom: 0;
            padding-bottom: 0;
        }}

        .control-section label {{
            display: block;
            margin-bottom: 12px;
            font-weight: 600;
            color: #003D7A;
            font-size: 1rem;
            font-family: 'DM Sans', sans-serif;
        }}

        .toggle-btn {{
            padding: 14px 28px;
            background: linear-gradient(135deg, #0047AB 0%, #003D7A 100%);
            color: white;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 600;
            font-size: 1rem;
            min-width: 200px;
            transition: all 0.3s ease;
        }}

        .toggle-btn:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(0, 71, 171, 0.3);
        }}

        .toggle-btn.enabled {{
            background: linear-gradient(135deg, #28a745 0%, #1e7e34 100%);
        }}

        .toggle-btn.disabled {{
            background: linear-gradient(135deg, #dc3545 0%, #bd2130 100%);
        }}

        .message-control {{
            display: flex;
            gap: 12px;
            align-items: flex-start;
        }}

        .message-control input {{
            flex: 1;
            padding: 12px 16px;
            border: 2px solid #e0e0e0;
            border-radius: 8px;
            font-size: 1rem;
            transition: all 0.3s ease;
        }}

        .message-control input:focus {{
            outline: none;
            border-color: #0047AB;
            box-shadow: 0 0 0 3px rgba(0, 71, 171, 0.1);
        }}

        .message-control button {{
            padding: 12px 24px;
            background: linear-gradient(135deg, #0047AB 0%, #003D7A 100%);
            color: white;
            border: none;
            border-radius: 8px;
            cursor: pointer;
            font-weight: 600;
            white-space: nowrap;
        }}

        .message-control button:hover {{
            transform: translateY(-2px);
            box-shadow: 0 4px 12px rgba(0, 71, 171, 0.3);
        }}

        .bookings-table {{
            background: #F5F0E8;
            border-radius: 12px;
            box-shadow: 0 4px 15px rgba(0, 71, 171, 0.1);
            overflow: hidden;
        }}

        .bookings-table h2 {{
            background: linear-gradient(135deg, #0047AB 0%, #003D7A 100%);
            color: white;
            padding: 24px;
            margin: 0;
            font-size: 1.3rem;
            font-family: 'DM Sans', sans-serif;
            font-weight: 600;
        }}

        table {{
            width: 100%;
            border-collapse: collapse;
        }}

        th {{
            background: #ffffff;
            padding: 16px;
            text-align: left;
            font-weight: 600;
            color: #003D7A;
            border-bottom: 2px solid #0047AB;
            font-family: 'DM Sans', sans-serif;
        }}

        td {{
            padding: 16px;
            border-bottom: 1px solid #e0e0e0;
        }}

        tr:hover {{
            background: #f8f9fa;
        }}

        .status {{
            display: inline-block;
            padding: 6px 14px;
            border-radius: 20px;
            font-size: 0.85rem;
            font-weight: 700;
            text-transform: capitalize;
        }}

        .status.pending {{
            background: #fff3cd;
            color: #856404;
        }}

        .status.confirmed {{
            background: #d4edda;
            color: #155724;
        }}

        .status.completed {{
            background: #cfe2ff;
            color: #084298;
        }}

        .status.cancelled {{
            background: #f8d7da;
            color: #721c24;
        }}

        .status-dropdown {{
            padding: 8px 12px;
            border: 2px solid #e0e0e0;
            border-radius: 6px;
            background: white;
            color: #003D7A;
            font-weight: 600;
            cursor: pointer;
            transition: all 0.3s ease;
        }}

        .status-dropdown:hover {{
            border-color: #0047AB;
            box-shadow: 0 0 0 2px rgba(0, 71, 171, 0.1);
        }}

        .status-dropdown:focus {{
            outline: none;
            border-color: #0047AB;
            box-shadow: 0 0 0 3px rgba(0, 71, 171, 0.1);
        }}

        .login-form {{
            background: #F5F0E8;
            padding: 50px;
            border-radius: 12px;
            box-shadow: 0 8px 24px rgba(0, 71, 171, 0.15);
            max-width: 420px;
            margin: 80px auto;
        }}

        .login-form h2 {{
            margin-bottom: 30px;
            color: #003D7A;
            font-size: 1.8rem;
            font-weight: 700;
            font-family: 'DM Sans', sans-serif;
        }}

        .form-group {{
            margin-bottom: 20px;
        }}

        .form-group label {{
            display: block;
            margin-bottom: 8px;
            font-weight: 600;
            color: #003D7A;
            font-family: 'DM Sans', sans-serif;
        }}

        .form-group input {{
            width: 100%;
            padding: 12px 15px;
            border: 2px solid #e0e0e0;
            border-radius: 6px;
            font-size: 1rem;
            transition: all 0.3s ease;
            font-family: 'DM Sans', sans-serif;
        }}

        .form-group input:focus {{
            outline: none;
            border-color: #0047AB;
            box-shadow: 0 0 0 3px rgba(0, 71, 171, 0.1);
        }}

        .form-group button {{
            width: 100%;
            padding: 13px;
            background: linear-gradient(135deg, #0047AB 0%, #003D7A 100%);
            color: white;
            border: none;
            border-radius: 6px;
            font-size: 1rem;
            cursor: pointer;
            font-weight: 700;
            letter-spacing: 0.5px;
            margin-top: 10px;
            transition: all 0.3s ease;
            font-family: 'DM Sans', sans-serif;
        }}

        .form-group button:hover {{
            transform: translateY(-2px);
            box-shadow: 0 6px 20px rgba(0, 71, 171, 0.3);
        }}

        .empty-state {{
            text-align: center;
            padding: 60px 40px;
            color: white;
            font-size: 1.1rem;
        }}

        .success-message {{
            background: #d4edda;
            color: #155724;
            padding: 16px;
            border-radius: 8px;
            margin-bottom: 20px;
            border-left: 4px solid #28a745;
        }}

        .error-message {{
            background: #f8d7da;
            color: #721c24;
            padding: 16px;
            border-radius: 8px;
            margin-bottom: 20px;
            border-left: 4px solid #dc3545;
        }}

        @media (max-width: 768px) {{
            header {{
                flex-direction: column;
                gap: 20px;
            }}
            .charts-grid {{
                grid-template-columns: 1fr;
            }}
            .message-control {{
                flex-direction: column;
            }}
        }}
    </style>
</head>
<body>
    <div class="container">
        {content}
    </div>
</body>
</html>"""


class AdminHandler(BaseHTTPRequestHandler):
    """Handle admin dashboard requests."""

    def log_message(self, format, *args):
        """Suppress default logging."""
        pass

    def send_json(self, status_code: int, data: dict) -> None:
        """Send JSON response."""
        response = json.dumps(data).encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", len(response))
        self.end_headers()
        self.wfile.write(response)

    def send_html(self, status_code: int, html: str) -> None:
        """Send HTML response."""
        html_bytes = html.encode("utf-8")
        self.send_response(status_code)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.send_header("Content-Length", len(html_bytes))
        self.send_header(
            "Content-Security-Policy",
            "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'"
        )
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("X-Frame-Options", "DENY")
        self.send_header("X-XSS-Protection", "1; mode=block")
        self.send_header("Referrer-Policy", "strict-origin-when-cross-origin")
        self.end_headers()
        self.wfile.write(html_bytes)

    def get_session_token(self) -> Optional[str]:
        """Extract session token from cookies."""
        cookie_header = self.headers.get("Cookie", "")
        for cookie in cookie_header.split(";"):
            if "session=" in cookie:
                return cookie.split("session=")[1].strip()
        return None

    def do_GET(self) -> None:
        """Handle GET requests."""
        path = urlparse(self.path).path

        try:
            token = self.get_session_token()

            if token and verify_session(token):
                # Logged in - show dashboard
                try:
                    stats = get_booking_statistics()
                    bookings = get_all_bookings(limit=50)

                    # Prepare chart data
                    status_counts = stats.get("by_status", {})
                    pending = status_counts.get("pending", 0)
                    confirmed = status_counts.get("confirmed", 0)
                    completed = status_counts.get("completed", 0)
                    cancelled = status_counts.get("cancelled", 0)

                    stats_html = f"""
                    <header>
                        <h1>📊 Light Touch Errands Admin</h1>
                        <form method="GET" action="/logout" style="margin: 0;">
                            <button type="submit" class="logout">Logout</button>
                        </form>
                    </header>

                    <div class="dashboard">
                        <div class="stat-card">
                            <h3>Total Bookings</h3>
                            <div class="stat-value">{stats['total_bookings']}</div>
                        </div>
                        <div class="stat-card pending">
                            <h3>Pending</h3>
                            <div class="stat-value">{pending}</div>
                        </div>
                        <div class="stat-card confirmed">
                            <h3>Confirmed</h3>
                            <div class="stat-value">{confirmed}</div>
                        </div>
                        <div class="stat-card completed">
                            <h3>This Week</h3>
                            <div class="stat-value">{stats['recent_7_days']}</div>
                        </div>
                    </div>

                    <div class="charts-grid">
                        <div class="chart-container">
                            <h2>📈 Bookings by Status</h2>
                            <canvas id="statusChart"></canvas>
                        </div>
                        <div class="chart-container">
                            <h2>📅 Weekly Activity</h2>
                            <canvas id="weeklyChart"></canvas>
                        </div>
                    </div>

                    <div class="control-panel">
                        <h2>⚙️ System Controls</h2>
                        <div class="control-section">
                            <label>Booking Form Status:</label>
                            <button id="toggleBookingsBtn" class="toggle-btn" onclick="toggleBookings()">
                                Loading...
                            </button>
                        </div>
                        <div class="control-section">
                            <label>Maintenance Message:</label>
                            <div class="message-control">
                                <input type="text" id="maintenanceMsg" placeholder="Enter maintenance message when bookings are disabled">
                                <button onclick="updateMaintenanceMessage()">Update</button>
                            </div>
                        </div>
                    </div>
                    """

                    if bookings:
                        table_rows = ""
                        for booking in bookings:
                            status = booking.get("status", "pending")
                            booking_id = booking.get("id")
                            created = booking.get("created_at", "")[:10]
                            customer_name = html.escape(booking.get('customer_name', 'N/A'))
                            customer_email = html.escape(booking.get('customer_email', 'N/A'))
                            customer_phone = html.escape(booking.get('customer_phone', 'N/A'))
                            service_type = html.escape(booking.get('service_type', 'N/A'))
                            table_rows += f"""
                                <tr>
                                    <td>{customer_name}</td>
                                    <td>{customer_email}</td>
                                    <td>{customer_phone}</td>
                                    <td>{service_type}</td>
                                    <td>{created}</td>
                                    <td>
                                        <select class="status-dropdown status {status}" data-booking-id="{booking_id}" onchange="updateBookingStatus(this)">
                                            <option value="pending" {'selected' if status == 'pending' else ''}>Pending</option>
                                            <option value="confirmed" {'selected' if status == 'confirmed' else ''}>Confirmed</option>
                                            <option value="completed" {'selected' if status == 'completed' else ''}>Completed</option>
                                            <option value="cancelled" {'selected' if status == 'cancelled' else ''}>Cancelled</option>
                                        </select>
                                    </td>
                                </tr>
                            """

                        content = f"""{stats_html}
                        <div class="bookings-table">
                            <h2>📋 Recent Bookings</h2>
                            <div style="overflow-x: auto;">
                                <table>
                                    <thead>
                                        <tr>
                                            <th>Customer</th>
                                            <th>Email</th>
                                            <th>Phone</th>
                                            <th>Service</th>
                                            <th>Date</th>
                                            <th>Status</th>
                                        </tr>
                                    </thead>
                                    <tbody>
                                        {table_rows}
                                    </tbody>
                                </table>
                            </div>
                        </div>

                        <script>
                        // Global chart instances for updating
                        let statusChart = null;
                        let weeklyChart = null;

                        // Initialize Status Chart
                        function initStatusChart() {{
                            const ctx1 = document.getElementById('statusChart').getContext('2d');
                            if (statusChart) statusChart.destroy();
                            statusChart = new Chart(ctx1, {{
                                type: 'doughnut',
                                data: {{
                                    labels: ['Pending', 'Confirmed', 'Completed', 'Cancelled'],
                                    datasets: [{{
                                        data: [{pending}, {confirmed}, {completed}, {cancelled}],
                                        backgroundColor: ['#FFC107', '#28a745', '#0047AB', '#dc3545'],
                                        borderColor: ['#fff', '#fff', '#fff', '#fff'],
                                        borderWidth: 2
                                    }}]
                                }},
                                options: {{
                                    responsive: true,
                                    maintainAspectRatio: true,
                                    plugins: {{
                                        legend: {{
                                            position: 'bottom',
                                            labels: {{
                                                font: {{ family: "'DM Sans'" }}
                                            }}
                                        }}
                                    }}
                                }}
                            }});
                        }}

                        // Initialize Weekly Chart
                        function initWeeklyChart() {{
                            const ctx2 = document.getElementById('weeklyChart').getContext('2d');
                            if (weeklyChart) weeklyChart.destroy();
                            weeklyChart = new Chart(ctx2, {{
                                type: 'line',
                                data: {{
                                    labels: ['Mon', 'Tue', 'Wed', 'Thu', 'Fri', 'Sat', 'Sun'],
                                    datasets: [{{
                                        label: 'Bookings',
                                        data: [12, 19, 8, 15, 22, 18, {stats.get('recent_7_days', 0)}],
                                        borderColor: '#0047AB',
                                        backgroundColor: 'rgba(0, 71, 171, 0.1)',
                                        fill: true,
                                        tension: 0.4,
                                        borderWidth: 3,
                                        pointRadius: 5,
                                        pointBackgroundColor: '#0047AB'
                                    }}]
                                }},
                                options: {{
                                    responsive: true,
                                    maintainAspectRatio: true,
                                    plugins: {{
                                        legend: {{
                                            display: true,
                                            position: 'top',
                                            labels: {{
                                                font: {{ family: "'DM Sans'" }}
                                            }}
                                        }}
                                    }},
                                    scales: {{
                                        y: {{
                                            beginAtZero: true
                                        }}
                                    }}
                                }}
                            }});
                        }}

                        // Refresh charts with fresh data
                        async function refreshCharts() {{
                            try {{
                                const response = await fetch('http://localhost:8001/admin-stats');
                                const stats = await response.json();

                                // Update status chart data
                                if (statusChart && statusChart.data) {{
                                    statusChart.data.datasets[0].data = [
                                        stats.pending,
                                        stats.confirmed,
                                        stats.completed,
                                        stats.cancelled
                                    ];
                                    statusChart.update();
                                }}
                            }} catch (error) {{
                                console.error('Failed to refresh charts:', error);
                            }}
                        }}

                        // Initialize charts on load
                        initStatusChart();
                        initWeeklyChart();

                        async function updateBookingStatus(dropdown) {{
                            const bookingId = dropdown.dataset.bookingId;
                            const newStatus = dropdown.value;
                            const oldStatus = dropdown.className.split(' ')[2];

                            dropdown.disabled = true;

                            try {{
                                const response = await fetch('http://localhost:8001/update-booking-status', {{
                                    method: 'POST',
                                    headers: {{'Content-Type': 'application/json'}},
                                    body: JSON.stringify({{
                                        booking_id: parseInt(bookingId),
                                        status: newStatus
                                    }})
                                }});

                                const result = await response.json();

                                if (result.success) {{
                                    dropdown.className = 'status-dropdown status ' + newStatus;
                                    alert('✓ Booking status updated to ' + newStatus);
                                    // Refresh charts immediately after status update
                                    await refreshCharts();
                                }} else {{
                                    dropdown.value = oldStatus;
                                    alert('❌ Error: ' + (result.error || 'Failed to update'));
                                }}
                            }} catch (error) {{
                                console.error('Error:', error);
                                dropdown.value = oldStatus;
                                alert('❌ Network error. Please try again.');
                            }} finally {{
                                dropdown.disabled = false;
                            }}
                        }}

                        async function toggleBookings() {{
                            const password = prompt('Enter admin password:');
                            if (!password) return;

                            const btn = document.getElementById('toggleBookingsBtn');
                            btn.disabled = true;

                            try {{
                                const response = await fetch('http://localhost:8001/toggle-bookings', {{
                                    method: 'POST',
                                    headers: {{'Content-Type': 'application/json'}},
                                    body: JSON.stringify({{ password }})
                                }});

                                const result = await response.json();

                                if (result.success) {{
                                    const newStatus = result.bookings_enabled;
                                    btn.textContent = newStatus ? '🟢 Bookings ENABLED' : '🔴 Bookings DISABLED';
                                    btn.className = 'toggle-btn ' + (newStatus ? 'enabled' : 'disabled');
                                    alert('✓ ' + result.message);
                                    setTimeout(() => location.reload(), 500);
                                }} else {{
                                    alert('❌ ' + (result.error || 'Failed'));
                                }}
                            }} catch (error) {{
                                console.error('Error:', error);
                                alert('❌ Network error: ' + error.message);
                            }} finally {{
                                btn.disabled = false;
                            }}
                        }}

                        async function updateMaintenanceMessage() {{
                            const password = prompt('Enter admin password:');
                            if (!password) return;

                            const message = document.getElementById('maintenanceMsg').value.trim();
                            if (!message) {{
                                alert('Please enter a message');
                                return;
                            }}

                            try {{
                                const response = await fetch('http://localhost:8001/update-maintenance-message', {{
                                    method: 'POST',
                                    headers: {{'Content-Type': 'application/json'}},
                                    body: JSON.stringify({{ password, message }})
                                }});

                                const result = await response.json();

                                if (result.success) {{
                                    alert('✓ Message updated');
                                }} else {{
                                    alert('❌ ' + (result.error || 'Failed'));
                                }}
                            }} catch (error) {{
                                console.error('Error:', error);
                                alert('❌ Network error: ' + error.message);
                            }}
                        }}

                        // Load initial booking status
                        document.addEventListener('DOMContentLoaded', async () => {{
                            try {{
                                const response = await fetch('http://localhost:8001/get-config');
                                const config = await response.json();
                                const btn = document.getElementById('toggleBookingsBtn');
                                const enabled = config.bookings_enabled;
                                btn.textContent = enabled ? '🟢 Bookings ENABLED' : '🔴 Bookings DISABLED';
                                btn.className = 'toggle-btn ' + (enabled ? 'enabled' : 'disabled');
                                if (config.maintenance_message) {{
                                    document.getElementById('maintenanceMsg').value = config.maintenance_message;
                                }}
                            }} catch (error) {{
                                console.error('Error loading config:', error);
                            }}
                        }});
                        </script>
                        """
                    else:
                        content = f"""{stats_html}
                        <div class="empty-state">
                            <h2>📭 No Bookings Yet</h2>
                            <p>Bookings will appear here when customers submit requests.</p>
                        </div>
                        """

                    self.send_html(200, generate_html(content))
                except Exception as e:
                    self.send_html(500, generate_html(f'<div style="color: white;"><h2>Error</h2><p>{str(e)}</p></div>'))
            else:
                # Not logged in - show login form
                content = """
                <header>
                    <h1>Light Touch Errands</h1>
                </header>
                <div class="login-form">
                    <h2>🔐 Admin Login</h2>
                    <form method="POST" action="/login">
                        <div class="form-group">
                            <label for="password">Password:</label>
                            <input type="password" id="password" name="password" required autofocus>
                        </div>
                        <button type="submit">Login</button>
                    </form>
                </div>
                """
                self.send_html(200, generate_html(content))

        except Exception as error:
            self.send_html(500, generate_html(f'<div style="color: white;"><h2>Server Error</h2></div>'))

    def do_POST(self) -> None:
        """Handle POST requests."""
        path = urlparse(self.path).path

        if path == "/login":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8")
            password = ""
            for param in body.split("&"):
                if "password=" in param:
                    password = param.split("=")[1]

            token = create_session(password)

            if token:
                content = """
                <header>
                    <h1>✓ Login Successful</h1>
                </header>
                <div class="empty-state">
                    <p>Redirecting to dashboard...</p>
                </div>
                <script>
                    document.cookie = "session=" + "{}" + "; path=/; max-age=28800; SameSite=Strict";
                    window.location = '/';
                </script>
                """.format(token)

                html = generate_html(content)
                encoded_html = html.encode("utf-8")
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Set-Cookie", f"session={token}; Path=/; Max-Age=28800; HttpOnly; SameSite=Strict")
                self.send_header("Content-Length", len(encoded_html))
                self.end_headers()
                self.wfile.write(encoded_html)
            else:
                content = """
                <header>
                    <h1>❌ Login Failed</h1>
                </header>
                <div style="background: white; max-width: 420px; margin: 40px auto; padding: 30px; border-radius: 12px;">
                    <p style="color: #721c24; margin-bottom: 20px;">Invalid password</p>
                    <a href="/" style="color: #0047AB; font-weight: 600;">Try again</a>
                </div>
                """
                self.send_html(401, generate_html(content))

        elif path == "/logout":
            content = """
            <header>
                <h1>✓ Logged Out</h1>
            </header>
            <div style="background: white; max-width: 420px; margin: 40px auto; padding: 30px; border-radius: 12px; text-align: center;">
                <p style="color: #155724; margin-bottom: 20px;">You have been logged out.</p>
                <a href="/" style="color: #0047AB; font-weight: 600;">Back to login</a>
            </div>
            """
            html = generate_html(content)
            encoded_html = html.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Set-Cookie", "session=; Path=/; Expires=Thu, 01 Jan 1970 00:00:00 UTC; HttpOnly")
            self.send_header("Content-Length", len(encoded_html))
            self.end_headers()
            self.wfile.write(encoded_html)
        else:
            self.send_html(404, generate_html('<div style="color: white;"><h2>404 - Page Not Found</h2></div>'))


def main() -> None:
    """Start the admin dashboard server."""
    setup_admin_password()

    server = ThreadingHTTPServer((HOST, PORT), AdminHandler)

    startup_message = (
        f"\n{'='*60}\n"
        f"Admin Dashboard is running\n"
        f"URL:      http://{HOST}:{PORT}\n"
        f"{'='*60}\n"
    )
    print(startup_message)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
