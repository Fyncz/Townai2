FROM python:3.12-slim

WORKDIR /app

# The whole website ships inside TownAI-Deploy.zip (already in the repo).
# This Dockerfile unpacks it during the build — nothing else to upload.
COPY TownAI-Deploy.zip /app/TownAI-Deploy.zip

RUN python3 -m zipfile -e /app/TownAI-Deploy.zip /app \
 && rm -f /app/Dockerfile \
 && python3 -m pip install --no-cache-dir numpy Pillow imageio-ffmpeg "playwright>=1.40"

RUN python3 -m playwright install --with-deps chromium

RUN mkdir -p /home/user /app/TownAI/jobs \
 && ln -sfn /app/roblox_chess /home/user/roblox_chess \
 && ln -sfn /app/Version3_Engine /home/user/Version3_Engine \
 && ln -sfn /app/Version1_Engine /home/user/Version1_Engine

WORKDIR /app/TownAI
EXPOSE 8791
CMD ["python3", "server.py"]
