FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt \
 && playwright install --with-deps chromium

COPY TownAI /app/TownAI
COPY roblox_chess /app/roblox_chess
COPY Version3_Engine /app/Version3_Engine
COPY Version1_Engine /app/Version1_Engine

# the engines use /home/user/... paths — link them to the bundled copies
RUN mkdir -p /home/user /app/TownAI/jobs \
 && ln -sfn /app/roblox_chess /home/user/roblox_chess \
 && ln -sfn /app/Version3_Engine /home/user/Version3_Engine \
 && ln -sfn /app/Version1_Engine /home/user/Version1_Engine

WORKDIR /app/TownAI
EXPOSE 8791
CMD ["python3", "server.py"]
