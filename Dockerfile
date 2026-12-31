FROM mcr.microsoft.com/playwright/python:v1.66.1-noble

USER root
ENV PLAYWRIGHT_BROWSERS_PATH=/ms-playwright

WORKDIR /app

# Copy the whole repo, then FIND the deploy zip wherever it is.
# This makes the build immune to the zip sitting in a folder or having
# a slightly different name (case, "(1)" suffix, etc.).
COPY . /src

RUN set -eu; \
    echo "--- repo files in build context ---"; \
    find /src -maxdepth 3 -type f | head -n 100; \
    ZIP="$(find /src -iname '*townai*deploy*.zip' | head -n 1)"; \
    echo "Deploy zip found: ${ZIP}"; \
    test -n "$ZIP"; \
    python3 -m zipfile -e "$ZIP" /app; \
    rm -rf /src; \
    rm -f /app/Dockerfile; \
    python3 -m pip install --no-cache-dir numpy Pillow imageio-ffmpeg

RUN mkdir -p /home/user /app/TownAI/jobs \
 && ln -sfn /app/roblox_chess /home/user/roblox_chess \
 && ln -sfn /app/Version3_Engine /home/user/Version3_Engine \
 && ln -sfn /app/Version1_Engine /home/user/Version1_Engine

WORKDIR /app/TownAI
EXPOSE 8791
CMD ["python3", "server.py"]
