"""設定の読み取りのテスト。

.env の書き方のちがいで、AI に渡す値が変わってしまわないかを確かめます。
ここは AI も DB も呼びません。
"""

from app.config import DEFAULT_MODEL, Settings


class TestModelName:
    """使うモデルの名前の決まり方"""

    def test_何も指定しなければ既定のモデルを使う(self) -> None:
        settings = Settings(_env_file=None)
        assert settings.model_name == DEFAULT_MODEL

    def test_env_に空で書かれていても既定のモデルに戻る(self) -> None:
        # .env.example には「ANTHROPIC_MODEL=」という空の行がある。
        # そのままコピーすると空文字が入るので、既定のモデルに戻す必要がある
        settings = Settings(_env_file=None, anthropic_model="")
        assert settings.model_name == DEFAULT_MODEL

    def test_空白だけでも既定のモデルに戻る(self) -> None:
        settings = Settings(_env_file=None, anthropic_model="   ")
        assert settings.model_name == DEFAULT_MODEL

    def test_名前が書いてあればそれを使う(self) -> None:
        settings = Settings(_env_file=None, anthropic_model="claude-sonnet-5-5")
        assert settings.model_name == "claude-sonnet-5-5"

    def test_前後の空白は取り除く(self) -> None:
        settings = Settings(_env_file=None, anthropic_model=" claude-haiku-5-5 ")
        assert settings.model_name == "claude-haiku-5-5"
