FROM python:3.10-slim

# Install FFmpeg and git (minimal, fast, no compiler bloat needed for binary wheels)
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg git && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Install Python packages
COPY requirements.txt .
RUN pip install --no-cache-dir --upgrade pip && pip install --no-cache-dir -r requirements.txt

# Copy application source
COPY . .

# Create runtime directories
RUN mkdir -p temp temp_files bgm fonts

CMD ["python", "-u", "bot.py"]
