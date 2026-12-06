FROM python:3.13-slim
ARG COMMIT_SHA=local-unverified
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 TZ=Asia/Seoul DATABASE_PATH=/data/deadline.sqlite3 DEPLOYED_COMMIT=${COMMIT_SHA}
LABEL org.opencontainers.image.revision=${COMMIT_SHA}
WORKDIR /app
COPY requirements.txt ./
RUN pip install --no-cache-dir --disable-pip-version-check -r requirements.txt && mkdir /data && chown 10001:10001 /data
COPY app ./app
USER 10001:10001
EXPOSE 8000
HEALTHCHECK --interval=10s --timeout=4s --start-period=15s --retries=3 CMD ["python", "-c", "import json,urllib.request; d=json.load(urllib.request.urlopen('http://127.0.0.1:8000/health',timeout=3)); assert d['status']=='ok' and d['database']=='ok'"]
CMD ["python", "-m", "uvicorn", "app.main:create_app", "--factory", "--host", "0.0.0.0", "--port", "8000"]
