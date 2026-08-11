# Base Image: Python 3.13 Slim Linux
FROM python:3.13-slim

# Prevent Python from writing .pyc files & buffer stdout/stderr
ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

# Set Working Directory inside container
WORKDIR /app

# Install System Dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    libpq-dev \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy Package Requirements and Install Python Dependencies
COPY requirements.txt /app/
RUN pip install --no-cache-dir -r requirements.txt

# Copy Project Files
COPY etl_pipeline /app/etl_pipeline
COPY generate_sample_data.py /app/
COPY main.py /app/
COPY tests /app/tests

# Create Directories for Data and Logs
RUN mkdir -p /app/data/raw /app/data/processed /app/logs

# Default Command: Execute ETL Pipeline Orchestrator
CMD ["python", "main.py"]
