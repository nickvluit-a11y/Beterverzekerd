# Beterverzekerd website. Railway builds this image and sets $PORT.
# Stage 1 builds the static site (Svelte); stage 2 builds the data and serves both.
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY web/ ./
RUN npm run build

FROM python:3.12-slim
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 PIP_NO_CACHE_DIR=1
WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .
# database and the site's JSON files from the committed CSVs, at image build time
RUN python -m pipeline.build_db && python -m pipeline.export_web
COPY --from=web /web/dist /app/web/dist

EXPOSE 8000
CMD uvicorn web.server:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips="*" --no-access-log
