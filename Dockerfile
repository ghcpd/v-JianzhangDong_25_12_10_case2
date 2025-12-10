FROM python:3.11-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    zip \
    sqlite3 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements
COPY requirements.txt .

# Install Python dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy application and test files
COPY input.py .
COPY input_backup.py .
COPY auto_test.py .
COPY run_test.sh .

# Create necessary directories
RUN mkdir -p logs config

# Make scripts executable
RUN chmod +x run_test.sh

# Set environment variables
ENV FLASK_APP=input.py
ENV FLASK_DEBUG=False
ENV PYTHONUNBUFFERED=1

# Expose Flask port
EXPOSE 5000

# Default command runs tests
CMD ["python", "auto_test.py"]
