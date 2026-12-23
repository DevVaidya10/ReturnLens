FROM node:26-bookworm-slim AS web
WORKDIR /build/frontend
COPY frontend/package*.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build:public

FROM python:3.14-slim-bookworm
WORKDIR /app
ENV HOST=0.0.0.0 PORT=8000 PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1
COPY backend/requirements-public.txt ./
RUN python -m pip install --no-cache-dir --only-binary=:all: -r requirements-public.txt && python -m pip check
COPY backend/app/public.py backend/app/
COPY backend/app/services/finance.py backend/app/services/
COPY --from=web /build/frontend/dist-public frontend/dist-public/
USER 10001:10001
HEALTHCHECK --interval=30s --timeout=5s CMD ["python", "-c", "import os,urllib.request; urllib.request.urlopen('http://127.0.0.1:'+os.environ['PORT']+'/healthz',timeout=3)"]
CMD ["python", "-m", "backend.app.public"]
