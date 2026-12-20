"""文字起こしから、やること・決まったこと・要約を取り出す。

取り出し方は2つあります。
- claude：Claude の API に1回だけ投げる（本番で使うほう）
- rule  ：AI を使わず、「〜までに」「お願いします」のような決まった言い方を手がかりに拾う
          （API キーが無くても、画面の流れを最後まで試せるようにするためのもの）

ここでは、**担当者の名前と期限を、話されたとおりの言葉のまま**受け取ります。
「健太くん」を「佐藤 健太」に直したり、「木曜までに」を日付に直したりするのは app/matching.py の仕事です。
そうすると、同じ姓の人がいて1人に決められないときに、AI に当てずっぽうで決めさせずに済みます。
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field

from app.config import settings

# Claude に渡す指示文。文字起こしと参加者は、このあとに付ける
SYSTEM_PROMPT = """\
あなたは、会議の文字起こしから「やること」と「決まったこと」を取り出す担当です。

守ること:
- 文字起こしに書かれていることだけを使う。書かれていないことを足さない
- 担当者は、会議で呼ばれたとおりの言葉のまま書く（例:「健太くん」「ヤマちゃん」「佐藤さん」）。
  フルネームに直さない。だれの話か分からないときは空の文字列にする
- 期限も、話されたとおりの言葉のまま書く（例:「木曜までに」「今週中」「来週の定例まで」）。
  日付に直さない。期限が出てこなければ空の文字列にする
- タスク1件ごとに、根拠になった文字起こしの一文を evidence にそのまま写す
- 雑談、あいさつ、音が聞こえないといったやりとりは、タスクにも決定事項にもしない
- 会議の終わりに「おさらい」がある場合は、そこで挙がったものを必ず入れる
- 同じ内容のタスクは1件にまとめる
- 答えは必ず record_meeting_followup の道具で返す。文章だけで答えない
"""

# Claude に、決まったかたちで答えさせるための道具（tool）の形
EXTRACTION_TOOL = {
    "name": "record_meeting_followup",
    "description": "会議から取り出した、やること・決まったこと・要約を記録する",
    "input_schema": {
        "type": "object",
        "properties": {
            "summary": {
                "type": "string",
                "description": "欠席した人が読んで分かる、3〜5行の要約",
            },
            "tasks": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "title": {"type": "string", "description": "やること（1文）"},
                        "assignee": {"type": "string", "description": "呼ばれたとおりの担当者名"},
                        "due": {"type": "string", "description": "話されたとおりの期限の言い方"},
                        "evidence": {"type": "string", "description": "根拠になった一文"},
                    },
                    "required": ["title", "assignee", "due", "evidence"],
                    "additionalProperties": False,
                },
            },
            "decisions": {
                "type": "array",
                "items": {
                    "type": "object",
                    "properties": {
                        "content": {"type": "string", "description": "決まったこと（1文）"},
                        "evidence": {"type": "string", "description": "根拠になった一文"},
                    },
                    "required": ["content", "evidence"],
                    "additionalProperties": False,
                },
            },
        },
        "required": ["summary", "tasks", "decisions"],
        "additionalProperties": False,
    },
    # strict：返ってくる中身が、上の形どおりだと保証してもらう
    "strict": True,
}


@dataclass
class ExtractedTask:
    title: str
    assignee: str = ""
    due: str = ""
    evidence: str = ""


@dataclass
class ExtractedDecision:
    content: str
    evidence: str = ""


@dataclass
class Extraction:
    """取り出した結果のまとまり"""

    summary: str = ""
    tasks: list[ExtractedTask] = field(default_factory=list)
    decisions: list[ExtractedDecision] = field(default_factory=list)
    # どの方法で取り出したか（claude / rule）
    extractor: str = ""


def choose_provider() -> str:
    """どの方法で取り出すかを決める"""
    if settings.ai_provider == "claude":
        return "claude"
    if settings.ai_provider == "rule":
        return "rule"
    # auto：キーがあれば Claude、無ければルール
    return "claude" if settings.anthropic_api_key else "rule"


def extract(transcript: str, participants: list[str]) -> Extraction:
    """文字起こしから、やること・決まったこと・要約を取り出す"""
    provider = choose_provider()
    if provider == "claude":
        return extract_with_claude(transcript, participants)
    return extract_with_rules(transcript, participants)


# ---- Claude を使う取り出し ----


def extract_with_claude(transcript: str, participants: list[str]) -> Extraction:
    # import をこの中に置くのは、ルールだけで動かすときに anthropic を読み込まずに済ませるため
    import anthropic

    client = anthropic.Anthropic(api_key=settings.anthropic_api_key)
    people = "、".join(participants) if participants else "（分かりません）"
    user_text = (
        f"この会議の参加者は次のとおりです：{people}\n\n"
        "次の文字起こしから、やること・決まったこと・要約を取り出して、"
        "record_meeting_followup の道具で記録してください。\n\n"
        f"----- 文字起こし ここから -----\n{transcript}\n----- 文字起こし ここまで -----"
    )

    message = client.messages.create(
        model=settings.model_name,
        max_tokens=16000,
        # effort：どれだけ丁寧に考えるか。このモデルの初期値は medium だが、
        # 担当者や期限の読み取りを間違えたくないので high にしている
        output_config={"effort": "high"},
        system=SYSTEM_PROMPT,
        tools=[EXTRACTION_TOOL],
        # 道具を使うよう強制する書き方は、いまのモデルでは断られるため auto にして、
        # 「必ず道具で返す」は指示文でお願いしている
        tool_choice={"type": "auto"},
        messages=[{"role": "user", "content": user_text}],
    )

    payload: dict = {}
    for block in message.content:
        if getattr(block, "type", "") == "tool_use":
            payload = dict(block.input)
            break

    if not payload:
        raise RuntimeError(
            "AI が決まったかたちで答えませんでした。もう一度試すか、"
            "AI_PROVIDER=rule にして取り込んでください"
        )

    return _from_payload(payload, "claude")


def _from_payload(payload: dict, extractor: str) -> Extraction:
    """AI が返したかたちを、このアプリの形に移しかえる"""
    tasks = []
    for item in payload.get("tasks") or []:
        title = str(item.get("title") or "").strip()
        if not title:
            continue
        tasks.append(
            ExtractedTask(
                title=title,
                assignee=str(item.get("assignee") or "").strip(),
                due=str(item.get("due") or "").strip(),
                evidence=str(item.get("evidence") or "").strip(),
            )
        )

    decisions = []
    for item in payload.get("decisions") or []:
        content = str(item.get("content") or "").strip()
        if not content:
            continue
        decisions.append(
            ExtractedDecision(content=content, evidence=str(item.get("evidence") or "").strip())
        )

    return Extraction(
        summary=str(payload.get("summary") or "").strip(),
        tasks=tasks,
        decisions=decisions,
        extractor=extractor,
    )


# ---- AI を使わない取り出し（API キーが無いときの代わり） ----

# 「やること」らしい言い方
TASK_CUES = (
    "までに",
    "お願いします",
    "お願いできますか",
    "やっておきます",
    "出します",
    "送ります",
    "確認します",
    "直します",
    "調べます",
    "作ります",
    "まとめます",
)

# 「決まったこと」らしい言い方
DECISION_CUES = ("ことにします", "で決まり", "に決めます", "入れません", "見送り", "やめましょう")

# 期限らしい言い方
DUE_PATTERN = re.compile(
    r"(今日中|本日中|明後日|明日|今週中|今週いっぱい|来週の定例まで|次の定例まで|来週まで|来週中|月末まで|月末|"
    r"\d{1,2}月\d{1,2}日|[月火水木金土日]曜までに|[月火水木金土日]曜)"
)

SPEAKER_LINE = re.compile(r"^(?P<speaker>[^:：]{2,20})[:：]\s*(?P<body>.+)$")


def extract_with_rules(transcript: str, participants: list[str]) -> Extraction:
    """決まった言い方を手がかりに、やること・決まったことを拾う。

    AI ほど正しくはありません。API キーが無くても画面の流れを試せるようにするためのものです。
    """
    tasks: list[ExtractedTask] = []
    decisions: list[ExtractedDecision] = []
    seen: set[str] = set()

    for raw_line in transcript.splitlines():
        line = raw_line.strip()
        matched = SPEAKER_LINE.match(line)
        if not matched:
            continue
        speaker = matched.group("speaker").strip()
        body = matched.group("body").strip()
        if len(body) < 8:
            continue

        for sentence in re.split(r"(?<=[。？！])", body):
            sentence = sentence.strip()
            if len(sentence) < 8:
                continue

            if any(cue in sentence for cue in DECISION_CUES):
                if sentence not in seen:
                    seen.add(sentence)
                    decisions.append(ExtractedDecision(content=sentence, evidence=line))
                continue

            if not any(cue in sentence for cue in TASK_CUES):
                continue

            due_match = DUE_PATTERN.search(sentence)
            assignee = _guess_assignee(sentence, participants) or speaker
            key = sentence[:40]
            if key in seen:
                continue
            seen.add(key)
            tasks.append(
                ExtractedTask(
                    title=sentence,
                    assignee=assignee,
                    due=due_match.group(1) if due_match else "",
                    evidence=line,
                )
            )

    summary = (
        "（AI を使わない取り出しのため、要約はありません。"
        "backend/.env に ANTHROPIC_API_KEY を入れると、Claude が要約します）"
    )
    return Extraction(
        summary=summary, tasks=tasks[:20], decisions=decisions[:10], extractor="rule"
    )


def _guess_assignee(sentence: str, participants: list[str]) -> str:
    """文の中に出てくる参加者の名前（姓・名）を1つ拾う"""
    for name in participants:
        for part in [name, name.replace(" ", "")] + name.split(" "):
            if part and len(part) >= 2 and part in sentence:
                return part
    return ""
