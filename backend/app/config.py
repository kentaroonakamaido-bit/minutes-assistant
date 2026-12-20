"""設定。手元では backend/.env から、本番（Cloud Run）では環境変数から読む。

.env は git に入れない（.env.example をコピーして作る）。値をコードやチャットに書かない。
使うときは `from app.config import settings` と書いて、`settings.database_url` のように読む。
"""

from pydantic_settings import BaseSettings, SettingsConfigDict

# 使う Claude のモデル。.env に何も書かないとき、空で書いたときは、これを使う
DEFAULT_MODEL = "claude-opus-5-5"


class Settings(BaseSettings):
    # 環境変数の名前は大文字（DATABASE_URL）、ここでの名前は小文字（database_url）。同じものとして読まれる
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    # DB の住所。何も書かなければ、手元の DB（compose.yaml の db）につなぐ
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/minutes"

    # ここから下は、使う機能を作るときに値を入れる（空のままでも起動する）
    jwt_secret: str = ""
    anthropic_api_key: str = ""
    google_client_id: str = ""
    google_client_secret: str = ""
    google_redirect_uri: str = ""

    # 文字起こしから中身を取り出す方法
    #   auto   ：API キーがあれば claude、無ければ rule（既定）
    #   claude ：Claude の API を使う
    #   rule   ：AI を使わず、決まった言い方を手がかりに取り出す（キーが無くても動く）
    ai_provider: str = "auto"

    # 使う Claude のモデル。.env で変えられる
    anthropic_model: str = DEFAULT_MODEL

    # ログインを許すメールアドレス（カンマ区切り）。初めての人が名簿の自分の行に結びつけられるのは、
    # ここに書いた人だけ。空のときは、すでに名簿に結びついているアドレスの人しかログインできない
    allowed_emails: str = ""

    @property
    def model_name(self) -> str:
        """実際に使うモデルの名前。

        .env に「ANTHROPIC_MODEL=」と空で書かれていると、上の既定値ではなく
        空文字が入ってしまうので、ここで既定のモデルに戻す。
        """
        return self.anthropic_model.strip() or DEFAULT_MODEL

    @property
    def allowed_email_list(self) -> list[str]:
        return [e.strip().lower() for e in self.allowed_emails.split(",") if e.strip()]

    @property
    def google_login_enabled(self) -> bool:
        """Google の値がそろっているか。そろっていないときは、手元用のログインに切り替わる"""
        return bool(self.google_client_id and self.google_client_secret and self.google_redirect_uri)


settings = Settings()
