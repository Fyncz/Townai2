FROM mcr.microsoft.com/playwright/python:v1.66.1-noble

USER root
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

WORKDIR /app

COPY requirements.txt /app/requirements.txt
COPY TownAI /app/TownAI
COPY roblox_chess /app/roblox_chess
COPY Version3_Engine /app/Version3_Engine
COPY Version1_Engine /app/Version1_Engine

RUN python -m pip install --break-system-packages --no-cache-dir -r /app/requirements.txt \
 && python -m playwright install chromium

RUN mkdir -p /home/user /app/TownAI/jobs \
 && ln -sfn /app/roblox_chess /home/user/roblox_chess \
 && ln -sfn /app/Version3_Engine /home/user/Version3_Engine \
 && ln -sfn /app/Version1_Engine /home/user/Version1_Engine

WORKDIR /app/TownAI
EXPOSE 8791
CMD ["python", "server.py"]
