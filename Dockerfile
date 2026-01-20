FROM python:3.9-slim

# Install FFmpeg (Audio ke liye zaroori hai)
RUN apt-get update && \
    apt-get install -y ffmpeg && \
    rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Requirements install karein
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Files copy karein
COPY . .

# Render port expose karega, lekin hum CMD se chalayenge
CMD ["python", "main.py"]
