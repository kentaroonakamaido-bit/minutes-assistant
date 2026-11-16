# API（FastAPI）のイメージ。compose の api と、本番（ECS）の api コンテナで使う

# 初期データの CSV の置き場所。ふだんは空。scripts/deploy.sh は、リポジトリの直下の samples/ を
# --build-context samples=samples で渡す（本番の一度きりのタスクで、scripts/seed.py が読む）
FROM scratch AS samples

FROM python:3.13-slim

# uv（Python のパッケージの道具）を、公式のイメージから取り出す
COPY --from=ghcr.io/astral-sh/uv:0.9 /uv /uvx /bin/

WORKDIR /app
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never

# 先に依存だけを入れる。コードだけを変えたときは、ここまでが前回の結果の使い回しになり、速い
COPY pyproject.toml uv.lock .python-version ./
RUN uv sync --locked --no-dev

COPY . .
COPY --from=samples / ./samples/

ENV PATH="/app/.venv/bin:$PATH"
EXPOSE 8000

# マイグレーションは、ここでは流さない（本番は scripts/deploy.sh が一度きりのタスクで流す）
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
