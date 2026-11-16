"""ルーター（3層の1つ目）。HTTP の入口だけを書く。

機能ごとのファイルは、最初から全部ある（持ち主はファイルの先頭と docs/team.md に書いてある）：
health.py（スターター）、users.py（/users/me はスターター、GET /users は B）、auth.py（A）、
series.py と meetings.py（B）、meeting_review.py（C）、tasks.py（D）。
自分の API は、自分のファイルの router に足す。router.py は、だれも直さない。
受け取った値を services に渡し、結果を schemas の形で返す。SQL や判断はここに書かない。
"""
