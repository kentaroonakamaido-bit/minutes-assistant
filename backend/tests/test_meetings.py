"""取り込み → 確認 → 確定 → タスク一覧、という流れのテスト（RFP の M-1〜M-3）。

AI は呼びません（conftest.py の fake_ai で差し替えています）。
ログインは、手元用のログイン（conftest.py の login）で済ませます。
"""

from collections.abc import Callable

from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.ai import ExtractedTask
from app.models import Member

# 2026-11-17 は火曜日
HELD_ON = "2026-11-17"

Login = Callable[[Member], None]


def _create(
    client: TestClient,
    members: list[Member],
    login: Login,
    viewer: Member,
    member_ids: list[int] | None = None,
) -> dict:
    login(viewer)
    res = client.post(
        "/api/meetings",
        json={
            "title": "プロダクト定例",
            "held_on": HELD_ON,
            "transcript": "テスト用の文字起こし",
            "member_ids": member_ids if member_ids is not None else [m.id for m in members],
        },
    )
    assert res.status_code == 201, res.text
    return res.json()


class TestCreateMeeting:
    def test_あだ名と曜日が解決されて要確認にならない(
        self,
        client: TestClient,
        members: list[Member],
        login: Login,
        fake_ai: list[ExtractedTask],
    ) -> None:
        fake_ai.append(
            ExtractedTask(
                title="検証環境で試して、結果を報告する",
                assignee="ヤマちゃん",
                due="木曜までに",
                evidence="ヤマちゃんが、検証環境で試して",
            )
        )

        body = _create(client, members, login, members[0])
        task = body["tasks"][0]

        assert task["assignee_name"] == "山本 直樹"
        assert task["due_on"] == "2026-11-19"
        assert task["needs_review"] is False
        # 会議で言われたとおりの言葉も残る
        assert task["assignee_raw"] == "ヤマちゃん"
        assert task["due_raw"] == "木曜までに"

    def test_同じ姓が2人いると要確認になり候補が返る(
        self,
        client: TestClient,
        members: list[Member],
        login: Login,
        fake_ai: list[ExtractedTask],
    ) -> None:
        fake_ai.append(
            ExtractedTask(title="お客さまに返事をする", assignee="佐藤さん", due="今日中")
        )

        body = _create(client, members, login, members[0])
        task = body["tasks"][0]

        assert task["assignee_id"] is None
        assert task["needs_review"] is True
        assert {c["name"] for c in task["candidates"]} == {"佐藤 健太", "佐藤 めぐみ"}

    def test_期限が無いと要確認になる(
        self,
        client: TestClient,
        members: list[Member],
        login: Login,
        fake_ai: list[ExtractedTask],
    ) -> None:
        fake_ai.append(ExtractedTask(title="あとで考える", assignee="田中さん", due=""))

        task = _create(client, members, login, members[0])["tasks"][0]

        assert task["due_on"] is None
        assert task["needs_review"] is True
        assert "期限" in task["review_note"]

    def test_決まったことと要約も入る(
        self,
        client: TestClient,
        members: list[Member],
        login: Login,
        fake_ai: list[ExtractedTask],
    ) -> None:
        body = _create(client, members, login, members[0])

        assert body["summary"] == "テスト用の要約"
        assert body["decisions"][0]["content"] == "SMS は最初のリリースに入れない"
        assert body["status"] == "draft"


class TestVisibility:
    """参加していない会議は見えない（RFP の M-4）"""

    def test_参加していない人からは一覧に出ない(
        self,
        client: TestClient,
        members: list[Member],
        login: Login,
        fake_ai: list[ExtractedTask],
    ) -> None:
        tanaka, kenta, megumi = members[0], members[1], members[2]
        _create(client, members, login, tanaka, member_ids=[tanaka.id, kenta.id])

        login(megumi)
        res = client.get("/api/meetings")

        assert res.status_code == 200
        assert res.json() == []

    def test_参加していない会議をidで開くと404になる(
        self,
        client: TestClient,
        members: list[Member],
        login: Login,
        fake_ai: list[ExtractedTask],
    ) -> None:
        tanaka, kenta, megumi = members[0], members[1], members[2]
        meeting = _create(client, members, login, tanaka, member_ids=[tanaka.id, kenta.id])

        login(megumi)
        res = client.get(f"/api/meetings/{meeting['id']}")

        assert res.status_code == 404

    def test_ログインしていないと401になる(self, client: TestClient) -> None:
        assert client.get("/api/meetings").status_code == 401

    def test_ログインしていないと名簿も見えない(self, client: TestClient) -> None:
        assert client.get("/api/members").status_code == 401


class TestConfirm:
    def test_要確認が残っていると確定できない(
        self,
        client: TestClient,
        members: list[Member],
        login: Login,
        fake_ai: list[ExtractedTask],
    ) -> None:
        fake_ai.append(ExtractedTask(title="返事をする", assignee="佐藤さん", due="今日中"))
        meeting = _create(client, members, login, members[0])

        res = client.post(f"/api/meetings/{meeting['id']}/confirm")

        assert res.status_code == 400
        assert "確認が終わっていない" in res.json()["detail"]

    def test_担当者を選ぶと要確認が外れて確定できる(
        self,
        client: TestClient,
        members: list[Member],
        login: Login,
        fake_ai: list[ExtractedTask],
    ) -> None:
        kenta = members[1]
        fake_ai.append(ExtractedTask(title="返事をする", assignee="佐藤さん", due="今日中"))
        meeting = _create(client, members, login, members[0])
        task_id = meeting["tasks"][0]["id"]

        fixed = client.patch(f"/api/tasks/{task_id}", json={"assignee_id": kenta.id})
        assert fixed.status_code == 200
        assert fixed.json()["needs_review"] is False
        # 人が直したことが記録される（うまくいったかを測る数字に使う）
        assert fixed.json()["edited_by_human"] is True

        confirmed = client.post(f"/api/meetings/{meeting['id']}/confirm")
        assert confirmed.status_code == 200
        assert confirmed.json()["status"] == "confirmed"
        assert confirmed.json()["tasks"][0]["confirmed"] is True


class TestTasks:
    def test_確定したタスクだけが一覧に出る(
        self,
        client: TestClient,
        members: list[Member],
        login: Login,
        fake_ai: list[ExtractedTask],
    ) -> None:
        fake_ai.append(
            ExtractedTask(title="検証環境で試す", assignee="ヤマちゃん", due="木曜までに")
        )
        meeting = _create(client, members, login, members[0])

        assert client.get("/api/tasks").json() == []

        client.post(f"/api/meetings/{meeting['id']}/confirm")
        tasks = client.get("/api/tasks").json()

        assert len(tasks) == 1
        assert tasks[0]["title"] == "検証環境で試す"
        assert tasks[0]["meeting_title"] == "プロダクト定例"

    def test_自分の分だけに絞り込める(
        self,
        client: TestClient,
        members: list[Member],
        login: Login,
        fake_ai: list[ExtractedTask],
    ) -> None:
        yamamoto = members[3]
        fake_ai.append(
            ExtractedTask(title="検証環境で試す", assignee="ヤマちゃん", due="木曜までに")
        )
        fake_ai.append(
            ExtractedTask(title="直し方の案を出す", assignee="健太くん", due="木曜までに")
        )
        meeting = _create(client, members, login, members[0])
        client.post(f"/api/meetings/{meeting['id']}/confirm")

        login(yamamoto)
        mine = client.get("/api/tasks?only_mine=true").json()

        assert [t["title"] for t in mine] == ["検証環境で試す"]

    def test_完了にできる(
        self,
        client: TestClient,
        members: list[Member],
        login: Login,
        fake_ai: list[ExtractedTask],
    ) -> None:
        fake_ai.append(
            ExtractedTask(title="検証環境で試す", assignee="ヤマちゃん", due="木曜までに")
        )
        meeting = _create(client, members, login, members[0])
        client.post(f"/api/meetings/{meeting['id']}/confirm")
        task_id = meeting["tasks"][0]["id"]

        res = client.patch(f"/api/tasks/{task_id}", json={"done": True})

        assert res.status_code == 200
        assert res.json()["done"] is True
        # 完了にしただけでは「人が直した」にはしない（AI の精度の数字をゆがめないため）
        assert res.json()["edited_by_human"] is False

    def test_拾いすぎたタスクを消せる(
        self,
        client: TestClient,
        members: list[Member],
        login: Login,
        fake_ai: list[ExtractedTask],
    ) -> None:
        fake_ai.append(ExtractedTask(title="雑談", assignee="田中さん", due="今日中"))
        meeting = _create(client, members, login, members[0])

        res = client.delete(f"/api/tasks/{meeting['tasks'][0]['id']}")

        assert res.status_code == 204
        after = client.get(f"/api/meetings/{meeting['id']}").json()
        assert after["tasks"] == []


class TestStats:
    def test_人が直した割合が出る(
        self,
        client: TestClient,
        members: list[Member],
        login: Login,
        fake_ai: list[ExtractedTask],
        db_session: Session,
    ) -> None:
        fake_ai.append(ExtractedTask(title="返事をする", assignee="佐藤さん", due="今日中"))
        fake_ai.append(
            ExtractedTask(title="検証環境で試す", assignee="ヤマちゃん", due="木曜までに")
        )
        meeting = _create(client, members, login, members[0])
        # 2件のうち1件だけ、人が担当者を直す
        client.patch(
            f"/api/tasks/{meeting['tasks'][0]['id']}", json={"assignee_id": members[1].id}
        )
        client.post(f"/api/meetings/{meeting['id']}/confirm")

        stats = client.get("/api/stats").json()

        assert stats["total_tasks"] == 2
        assert stats["human_edit_rate"] == 50
        assert stats["confirmed_meetings"] == 1
