"""パスワードと JWT（ログイン）の部品。

パスワードのハッシュは、初期データ（scripts/seed.py）でも使うので、最初から入れている。
JWT の create_access_token と decode_token は、機能 A（ログイン）の担当が Section 15.1 でここに足す。
"""

from pwdlib import PasswordHash

# argon2 でハッシュにする（pwdlib のおすすめの設定）。パスワードそのものは保存しない
_password_hash = PasswordHash.recommended()


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    return _password_hash.verify(password, password_hash)
