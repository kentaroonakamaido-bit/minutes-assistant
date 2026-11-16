"""抽出結果の DB の読み書き（ItemRepository）。持ち主：機能 C。

抽出結果（items）の保存、一覧、直す、消す。item は meeting_id と item_id の両方で探す
（ほかの会議の item を、id だけで直せないようにする）。
"""
