"""抽出のサービス（ExtractService.run(meeting_id, user)）。持ち主：機能 C。

POST /meetings/{meeting_id}/extract：会議を get_visible で確かめ、app/llm/client.py の extract_items で抽出し、
期限の言い方を app/services/dates.py の resolve_due で日付に直して、抽出結果（items）を下書きとして保存する。
テストでは、このモジュールの extract_items を置き換える（monkeypatch.setattr(extract_service, "extract_items", fake)）。
"""
