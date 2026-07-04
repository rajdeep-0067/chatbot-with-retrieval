# Use official lightweight Python image
FROM python:3.13-slim

# Set working directory in container
WORKDIR /app

# Install system dependencies needed for compiling FAISS or other tools
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgomp1 \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements file first to leverage Docker cache
COPY requirements.txt .

# Install dependencies
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend app source code
COPY . /app/backend

# Expose FastAPI port
EXPOSE 8000

# Set Python Path
ENV PYTHONPATH=/app

# Start the application using uvicorn
CMD ["uvicorn", "backend.app:app", "--host", "0.0.0.0", "--port", "8000"]
