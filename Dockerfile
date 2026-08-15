FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    DENO_INSTALL=/usr/local \
    PATH="/usr/local/bin:${PATH}"

RUN apt-get update \
    && apt-get install -y --no-install-recommends ffmpeg curl unzip ca-certificates \
    && rm -rf /var/lib/apt/lists/*

# yt-dlp needs a JS runtime to solve YouTube's signature challenges on some
# formats; without one, format extraction succeeds but the actual media URL
# comes back 403 Forbidden. Deno is yt-dlp's supported lightweight runtime.
RUN curl -fsSL https://deno.land/install.sh | sh \
    && ln -s /usr/local/bin/deno /usr/bin/deno

WORKDIR /app

COPY bot/requirements.txt .
RUN pip install -r requirements.txt

COPY bot/ .
RUN mkdir -p downloads

CMD ["python", "main.py"]
