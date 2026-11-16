"""ログインの入出力の型（Pydantic v2）。持ち主：機能 A。

POST /auth/login で送るもの（email、password）と、返すもの（id、name、role）など。
パスワードやハッシュを、返す型に入れない。
"""
