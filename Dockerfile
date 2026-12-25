FROM node:26-bookworm-slim AS web
WORKDIR /build/frontend
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build:demo

FROM python:3.14-slim-bookworm AS python-base
WORKDIR /app
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 OMP_NUM_THREADS=2 OPENBLAS_NUM_THREADS=1 MPLCONFIGDIR=/tmp/mpl HOME=/tmp
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 && rm -rf /var/lib/apt/lists/*
COPY backend/requirements-demo.txt ./
RUN python -m pip install --no-cache-dir --only-binary=:all: -r requirements-demo.txt && python -m pip check
COPY ml/v2.py ml/

FROM python-base AS training
COPY ml/demo.py ml/baskets.py ml/monitor.py ml/anomaly_detection.py ml/
RUN python -m ml.demo

FROM python-base
ENV HOST=0.0.0.0 PORT=8197
COPY backend/app/demo.py backend/app/main.py backend/app/basket.py backend/app/
COPY backend/app/services/finance.py backend/app/services/
COPY --from=training /app/.demo/ .demo/
COPY --from=web /build/frontend/dist-demo/ frontend/dist-demo/
USER 10001:10001
HEALTHCHECK --start-period=60s --interval=10s --timeout=5s --retries=3 CMD ["python", "-c", "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/healthz',timeout=3)"]
CMD ["python", "-m", "backend.app.demo"]
