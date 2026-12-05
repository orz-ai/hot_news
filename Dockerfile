# syntax=docker/dockerfile:1.7

FROM python:3.11-slim-bookworm

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HOTNEWS_APP_HOST=0.0.0.0 \
    HOTNEWS_APP_PORT=18080

WORKDIR /app

RUN --mount=type=cache,target=/var/cache/apt,sharing=locked \
    --mount=type=cache,target=/var/lib/apt/lists,sharing=locked \
    apt-get -o Acquire::Retries=5 update \
    && for attempt in 1 2 3; do \
        apt-get \
            -o Acquire::Retries=5 \
            -o APT::Keep-Downloaded-Packages=true \
            install -y --no-install-recommends \
            ca-certificates \
            chromium \
            chromium-driver \
            fonts-liberation \
            fonts-noto-cjk \
            tzdata \
        && break; \
        if [ "$attempt" = "3" ]; then exit 1; fi; \
        sleep 5; \
    done

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN groupadd --gid 10001 hotnews \
    && useradd --uid 10001 --gid hotnews --create-home --shell /usr/sbin/nologin hotnews \
    && mkdir -p /app/logs \
    && chown -R hotnews:hotnews /app

USER hotnews

EXPOSE 18080

HEALTHCHECK --interval=30s --timeout=5s --start-period=45s --retries=3 \
    CMD python -c "import os, urllib.request; urllib.request.urlopen('http://127.0.0.1:' + os.environ.get('HOTNEWS_APP_PORT', '18080') + '/health', timeout=3)"

CMD ["python", "run.py"]
