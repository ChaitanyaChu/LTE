FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    nginx \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application files
COPY backend.py .
COPY database.py .
COPY file_handler.py .
COPY audit_log.py .
COPY index.html .
COPY config.json .
COPY css/ css/
COPY js/ js/

# Create necessary directories
RUN mkdir -p data logs

# Expose ports
EXPOSE 8000 8001 8002

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \
    CMD python -c "import urllib.request; urllib.request.urlopen('http://localhost:8001/get-config').read()"

# Start application
CMD ["python", "backend.py"]
