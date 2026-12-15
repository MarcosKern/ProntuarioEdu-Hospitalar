FROM python:3.12-alpine3.23@sha256:9a7b46da82fe49a9118e0aa7e35ac3b831aa53ad4f4ebf3e16654732bc958a62
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
WORKDIR /app
COPY requirements.txt .
RUN --mount=type=secret,id=proxy_ca \
    if [ -f /run/secrets/proxy_ca ]; then export PIP_CERT=/run/secrets/proxy_ca; fi; \
    python -m pip install --no-cache-dir -r requirements.txt
RUN adduser -D -u 1000 web
COPY --chown=web:web src/ .
USER web
EXPOSE 3000
CMD ["python", "-m", "django", "runserver", "0.0.0.0:3000", "--settings=portal.settings", "--noreload", "--insecure"]
