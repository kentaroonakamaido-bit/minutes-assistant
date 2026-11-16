"""LLM（Claude の API）を呼ぶところ。モデル名は、このファイルの MODEL の1か所だけに書く。

抽出の関数 extract_items(transcript, roster, attendees, held_on) は、機能 C の担当がここに足す。
指示文は backend/prompts/extract.md、受け取る形は app/llm/schemas.py の Extraction（Section 7.1）。

    res = await client.messages.parse(model=MODEL, max_tokens=16000, system=system_prompt,
        messages=[{"role": "user", "content": user_content}], output_format=Extraction)

気をつけること：
- 1回の抽出につき、呼ぶのは1回だけ
- 断られた（stop_reason が "refusal"）、結果が空、などのときは ExtractionError にする
- 返ってきた文が Extraction の形でないと、messages.parse が pydantic の ValidationError を出す。
  つながらない・上限などの anthropic.APIError と一緒に捕まえて、ExtractionError にする
- テストと CI では本物を呼ばない（tests/conftest.py が呼べないようにしている）
"""

from anthropic import AsyncAnthropic

from app.core.config import settings

MODEL = "claude-opus-5-5"

# API キーは backend/.env の ANTHROPIC_API_KEY（本番は SSM Parameter Store から環境変数で渡る）。
# .env の値は Settings に読み込まれるだけで、環境変数にはならないので、ここで明示して渡す
client = AsyncAnthropic(api_key=settings.anthropic_api_key or None)


class ExtractionError(Exception):
    """LLM が使えない、または結果の形が読み取れない。API は 503 を返す"""
