"""ログインの Cookie の設定（app/core/config.py）を確かめる。DB は使わない。"""

from app.core.config import Settings


def make_settings(**values: object) -> Settings:
    # backend/.env を読まずに、渡した値だけで設定を作る
    return Settings(_env_file=None, postgres_password="test", **values)


def test_cookie_is_lax_and_not_secure_locally() -> None:
    settings = make_settings(app_env="local")

    assert (settings.cookie_samesite, settings.cookie_secure) == ("lax", False)


def test_cookie_is_strict_but_still_not_secure_in_production() -> None:
    # 本番の ALB は HTTP なので、Secure を付けるとログインできなくなる（ブートキャンプの制約）
    settings = make_settings(app_env="production")

    assert (settings.cookie_samesite, settings.cookie_secure) == ("strict", False)
