"""利用者の入出力の型。共通のファイル。

UserMe（GET /users/me）は最初からある（スターター）。GET /users（名簿）の1行の形は、機能 B が足す。
password_hash は、どの型にも入れない。
"""

from pydantic import BaseModel, ConfigDict


class UserMe(BaseModel):
    """ログインしている人"""

    model_config = ConfigDict(from_attributes=True)  # User の行から作れるようにする

    id: int
    name: str
    email: str
    role: str
