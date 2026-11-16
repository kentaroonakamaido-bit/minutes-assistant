from pydantic import BaseModel, ConfigDict


class UserMe(BaseModel):
    """ログインしている人"""

    model_config = ConfigDict(from_attributes=True)  # User の行から作れるようにする

    id: int
    name: str
    email: str
    role: str
