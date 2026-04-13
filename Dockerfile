FROM python:3.13-slim

# Set the working directory natively inside the container
WORKDIR /app

# Prevent Python from writing .pyc files
ENV PYTHONDONTWRITEBYTECODE=1
# Force Python stdout/stderr to be unbuffered to see logs in real time
ENV PYTHONUNBUFFERED=1

# Install required system dependencies (if any required by pandas/cryptography)
RUN apt-get update \
    && apt-get install -y gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy local requirements and install dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy the entire project code into the container
COPY . .

# Expose port 8000 for FastAPI
EXPOSE 8000

# Run the API single-process Uvicorn strictly to maintain In-Memory Dictionary States
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
