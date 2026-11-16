"""議事録の取り込みの入出力の型（Pydantic v2）。持ち主：機能 B。

POST /meetings で送るもの（series_id、held_on、attendee_ids、transcript（1〜20000字））と、
返すもの（id、status）など。入力の決まりは Field で書く。
"""
