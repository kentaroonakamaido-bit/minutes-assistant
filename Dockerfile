# 公開用のイメージ。1つのコンテナで、FastAPI が API と画面の両方を返す（Cloud Run で動かす）
#   手元で試す：docker build -t minutes-assistant .

# ---- 1. 画面（React）をビルドする ----
FROM node:24-slim AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# ---- 2. API（FastAPI）のイメージに、ビルドした画面を入れる ----
FROM python:3.13-slim
COPY --from=ghcr.io/astral-sh/uv:0.13 /uv /bin/uv
WORKDIR /app

# 先にライブラリだけを入れる（コードだけを変えたときに、ここをやり直さずに済む）
COPY backend/pyproject.toml backend/uv.lock ./
RUN uv sync --frozen --no-dev --no-cache

COPY backend/ ./
# app/main.py は、static フォルダがあれば、その中身を画面として返す
COPY --from=frontend /frontend/dist ./static

ENV PATH="/app/.venv/bin:$PATH" \
    PYTHONUNBUFFERED=1

# Cloud Run は、待ち受けるポートの番号を環境変数 PORT で渡す（既定は 8080）
ENV PORT=8080
EXPOSE 8080

# 起動のたびに、まだ流していないマイグレーションを DB に流してから、アプリを動かす
CMD ["sh", "-c", "alembic upgrade head && exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT}"]
