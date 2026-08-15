# Single-stage build for production
FROM python:3.11-slim

WORKDIR /app

# Install all dependencies
RUN apt-get update && apt-get install -y \
    gcc \
    nginx \
    curl \
    && rm -rf /var/lib/apt/lists/* \
    && apt-get clean

# Copy and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir email-validator==2.1.0

# Create application user (non-root)
RUN useradd -m -u 1000 appuser

# Copy application files
COPY backend.py .
COPY admin.py .
COPY database.py .
COPY file_handler.py .
COPY audit_log.py .
COPY index.html .
COPY css/ css/
COPY js/ js/

# Copy Nginx configuration
COPY nginx.conf /etc/nginx/sites-available/default

# Create necessary directories with proper permissions
RUN mkdir -p data logs data/uploads data/.sessions \
    && chown -R appuser:appuser /app /var/log/nginx \
    && chmod 755 data data/uploads data/.sessions \
    && chmod 700 data/.sessions

# Set secure file permissions
RUN chmod 640 *.py

# Switch to non-root user
USER appuser

# Expose ports
EXPOSE 8000 8001 8002

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD curl -f http://localhost:8001/get-config || exit 1

# Start application
CMD ["python", "backend.py"]
