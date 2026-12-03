FROM python:3.13-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1

WORKDIR /app

# gettext builds the translation files (.po -> .mo) for Russian and English
RUN apt-get update \
    && apt-get install -y --no-install-recommends gettext \
    && rm -rf /var/lib/apt/lists/*

# Dependencies first, so a code change does not reinstall them
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

RUN django-admin compilemessages --ignore=.venv

# Commit the image was built from; shown by /healthz/ and the qaldyk_app_info metric.
# Declared last: it changes on every build and would otherwise void the cache above.
ARG APP_VERSION=dev
ENV APP_VERSION=${APP_VERSION}
LABEL org.opencontainers.image.title="qaldyk-server" \
      org.opencontainers.image.description="Qaldyq: smart waste collection for Almaty" \
      org.opencontainers.image.source="https://github.com/usheydudhdyudi55434-png/qaldyk-server" \
      org.opencontainers.image.revision="${APP_VERSION}"

EXPOSE 8000

# Docker marks the container unhealthy when the app or its database stops answering
HEALTHCHECK --interval=15s --timeout=5s --start-period=30s --retries=3 \
    CMD ["python", "-c", "import urllib.request,sys; sys.exit(0 if urllib.request.urlopen('http://127.0.0.1:8000/healthz/', timeout=4).status == 200 else 1)"]

CMD ["python", "manage.py", "runserver", "0.0.0.0:8000"]
