"""設定。手元では backend/.env から、本番（ECS）では環境変数から読む。

.env は git に入れない（.env.example をコピーして作る）。値をコードやチャットに書かない。
"""

from typing import Literal, Self

from pydantic import ValidationError, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # local（手元）か production（AWS）か。本番では ECS のタスク定義が production を渡す
    app_env: Literal["local", "production"] = "local"

    # DB の住所。本番は SSM から DATABASE_URL が入る。
    # 手元と compose では DATABASE_URL を書かず、下の部品から組み立てる
    database_url: str = ""
    postgres_user: str = "postgres"
    postgres_password: str = ""
    db_host: str = "localhost"  # compose の api コンテナの中では db
    db_port: int = 5432
    postgres_db: str = "training_db"

    # JWT の署名の鍵（openssl rand -hex 32 で作る）。機能 A（ログイン）で使う
    jwt_secret: str = ""
    # Claude の API キー。app/llm/client.py で使う
    anthropic_api_key: str = ""
    # 初期データ（scripts/seed.py）で、名簿の8名に付ける最初のパスワード
    seed_password: str = ""

    @model_validator(mode="after")
    def _build_database_url(self) -> Self:
        if not self.database_url:
            if not self.postgres_password:
                raise ValueError("POSTGRES_PASSWORD が空です")
            self.database_url = URL.create(
                "postgresql+psycopg",
                username=self.postgres_user,
                password=self.postgres_password,
                host=self.db_host,
                port=self.db_port,
                database=self.postgres_db,
            ).render_as_string(hide_password=False)
        return self

    @property
    def cors_origins(self) -> list[str]:
        """画面の開発サーバ（Vite）から API を呼べるようにする。本番は nginx が同じオリジンで返すので要らない"""
        return ["http://localhost:5173"] if self.app_env == "local" else []

    @property
    def cookie_samesite(self) -> Literal["lax", "strict"]:
        """Cookie の SameSite。手元は lax、本番は strict（機能 A で使う）"""
        return "lax" if self.app_env == "local" else "strict"


def _load_settings() -> Settings:
    try:
        return Settings()
    except ValidationError as e:
        reasons = "、".join(str(err["msg"]).removeprefix("Value error, ") for err in e.errors())
        raise RuntimeError(
            f"設定が足りないか、形が違います（{reasons}）。"
            "backend/.env.example をコピーして backend/.env を作り、値を入れてください。"
        ) from e


settings = _load_settings()
