"""抽出と確認・修正の入出力の型（Pydantic v2）。持ち主：機能 C。

GET /meetings/{meeting_id} の形（会議、参加者、抽出結果の items）、items を直すときに送るもの、
POST /meetings/{meeting_id}/confirm の結果 ConfirmResult（status、created_tasks）など。
LLM から受け取る形（ExtractedItem、Extraction）は、ここではなく app/llm/schemas.py に書く。
"""
