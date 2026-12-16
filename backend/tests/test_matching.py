"""名寄せと期限の解決のテスト（RFP 10章「AI が間違えやすいところへの備え」）。

ここは AI を呼ばないので、何度でも同じ結果になります。
"""

import datetime as dt

import pytest

from app.matching import MemberLike, resolve_assignee, resolve_due

# samples/チーム名簿.csv と同じ顔ぶれ
TANAKA = MemberLike(1, "田中 大輔", ["田中さん", "大輔さん"])
SATO_KENTA = MemberLike(2, "佐藤 健太", ["佐藤さん", "健太くん"])
SATO_MEGUMI = MemberLike(3, "佐藤 めぐみ", ["佐藤さん", "めぐみさん"])
SUZUKI = MemberLike(4, "鈴木 一郎", ["鈴木さん"])
YAMAMOTO = MemberLike(5, "山本 直樹", ["山本さん", "ヤマちゃん"])

ALL = [TANAKA, SATO_KENTA, SATO_MEGUMI, SUZUKI, YAMAMOTO]

# 2026-11-17 は火曜日（プロダクト定例の日）
MEETING_DATE = dt.date(2026, 11, 17)


class TestResolveAssignee:
    def test_あだ名で1人に決まる(self) -> None:
        assert resolve_assignee("ヤマちゃん", ALL).member_id == YAMAMOTO.id

    def test_下の名前の呼び方で1人に決まる(self) -> None:
        assert resolve_assignee("健太くん", ALL).member_id == SATO_KENTA.id

    def test_フルネームで1人に決まる(self) -> None:
        assert resolve_assignee("佐藤 めぐみ", ALL).member_id == SATO_MEGUMI.id

    def test_同じ姓が2人いると決めずに要確認にする(self) -> None:
        result = resolve_assignee("佐藤さん", ALL)

        assert result.member_id is None
        assert result.needs_review is True
        assert sorted(result.candidate_ids) == [SATO_KENTA.id, SATO_MEGUMI.id]
        assert "2人" in result.note

    def test_会議に出ていない人は候補から外れるので1人に決まる(self) -> None:
        # 佐藤 めぐみが欠席した会議では、「佐藤さん」は健太のことだと決められる
        result = resolve_assignee("佐藤さん", [TANAKA, SATO_KENTA, YAMAMOTO])

        assert result.member_id == SATO_KENTA.id
        assert result.needs_review is False

    def test_名簿にいない名前は要確認にする(self) -> None:
        result = resolve_assignee("青木さん", ALL)

        assert result.member_id is None
        assert result.needs_review is True

    def test_人ではない言葉は要確認にする(self) -> None:
        assert resolve_assignee("総務", ALL).needs_review is True

    def test_読み取れなかったときは要確認にする(self) -> None:
        assert resolve_assignee("", ALL).needs_review is True


class TestResolveDue:
    def test_曜日は会議の日から見て次のその曜日になる(self) -> None:
        # 火曜の会議で「木曜までに」→ 2日後の木曜
        result = resolve_due("木曜までに", MEETING_DATE)

        assert result.due_on == dt.date(2026, 11, 19)
        assert result.needs_review is False

    def test_来週の曜日は1週間あとになる(self) -> None:
        assert resolve_due("来週の木曜", MEETING_DATE).due_on == dt.date(2026, 11, 26)

    def test_次の定例は次の火曜になる(self) -> None:
        assert resolve_due("次の定例まで", MEETING_DATE).due_on == dt.date(2026, 11, 24)

    def test_今日中は会議の日になる(self) -> None:
        assert resolve_due("今日中", MEETING_DATE).due_on == MEETING_DATE

    def test_月日の指定をそのまま日付にする(self) -> None:
        assert resolve_due("11月20日", MEETING_DATE).due_on == dt.date(2026, 11, 20)

    def test_会議より前の月日は翌年とみなす(self) -> None:
        assert resolve_due("1月5日", MEETING_DATE).due_on == dt.date(2027, 1, 5)

    def test_月末はその月の最終日になる(self) -> None:
        assert resolve_due("月末まで", MEETING_DATE).due_on == dt.date(2026, 11, 30)

    @pytest.mark.parametrize(
        ("raw", "expected"),
        [("今週中", dt.date(2026, 11, 20)), ("来週まで", dt.date(2026, 11, 27))],
    )
    def test_あいまいな言い方は日付に直したうえで要確認にする(
        self, raw: str, expected: dt.date
    ) -> None:
        result = resolve_due(raw, MEETING_DATE)

        assert result.due_on == expected
        assert result.needs_review is True
        assert raw in result.note

    def test_期限が無いときは要確認にする(self) -> None:
        result = resolve_due("", MEETING_DATE)

        assert result.due_on is None
        assert result.needs_review is True

    def test_日付に直せない言い方は要確認にする(self) -> None:
        result = resolve_due("なるはやで", MEETING_DATE)

        assert result.due_on is None
        assert result.needs_review is True
