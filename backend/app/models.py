"""テーブルの定義（モデル）を書く場所。最初は、土台の Base だけが入っている。

テーブルを足すときは、Base を継承したクラスをここに書く（SQLAlchemy 2 の Mapped と mapped_column）。
そのあと、マイグレーションを作って DB に流す：

    uv run alembic revision --autogenerate -m "変更の説明"
    uv run alembic upgrade head
"""

from sqlalchemy.orm import DeclarativeBase


class Base(DeclarativeBase):
    """すべてのモデルの親。Alembic は、Base につながるモデルを見て差分を作る"""
