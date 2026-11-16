"""ルーター（3層の1つ目）。HTTP の入口だけを書く。

1つの機能に1つのファイル（auth.py、users.py、series.py、meetings.py、tasks.py）。
受け取った値を services に渡し、結果を schemas の形で返す。SQL や判断はここに書かない。
"""
