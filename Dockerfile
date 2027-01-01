FROM mcr.microsoft.com/playwright/python:v1.66.1-noble

USER root
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

WORKDIR /app

COPY . /src

RUN set -eu; \
    echo "--- files in build context ---"; \
    find /src -type f | head -n 100; \
    if [ -f /src/TownAI/server.py ]; then \
        echo "Using loose TownAI files from repo root"; \
        cp -a /src/TownAI /app/; \
        if [ -d /src/roblox_chess ]; then cp -a /src/roblox_chess /app/; fi; \
        if [ -d /src/Version3_Engine ]; then cp -a /src/Version3_Engine /app/; fi; \
        if [ -d /src/Version1_Engine ]; then cp -a /src/Version1_Engine /app/; fi; \
    else \
        ZIP="$(find /src -iname '*townai*deploy*.zip' | head -n 1)"; \
        if [ -z "$ZIP" ]; then ZIP="$(find /src -iname '*.zip' | head -n 1)"; fi; \
        echo "Deploy zip found: ${ZIP}"; \
        test -n "$ZIP"; \
        python3 -m zipfile -e "$ZIP" /app; \
        rm -f /app/Dockerfile; \
    fi; \
    rm -rf /src; \
    ls /app

RUN python3 -m py_compile /app/TownAI/server.py && echo "server.py OK"

RUN python3 -m pip install --break-system-packages --no-cache-dir numpy Pillow imageio-ffmpeg scipy playwright==1.66.1 \
 && python3 -m playwright install chromium
RUN python3 -m pip install --break-system-packages --no-cache-dir playwright==1.66.1 || true

RUN mkdir -p /home/user /app/TownAI/jobs \
 && ln -sfn /app/roblox_chess /home/user/roblox_chess \
 && ln -sfn /app/Version3_Engine /home/user/Version3_Engine \
 && ln -sfn /app/Version1_Engine /home/user/Version1_Engine

WORKDIR /app/TownAI
EXPOSE 8791
CMD ["python3", "server.py"]
