FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends nginx supervisor && rm -rf /var/lib/apt/lists/*
COPY deploy/railway/nginx.conf /app/deploy/railway/nginx.conf
COPY frontend/index.html /app/static/index.html
COPY tests/integration/railway_nginx_smoke.py /test.py
RUN useradd --create-home paperplane
USER paperplane
RUN nginx -t -c /app/deploy/railway/nginx.conf
CMD ["python", "/test.py"]
