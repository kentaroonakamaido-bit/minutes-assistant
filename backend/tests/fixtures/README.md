# tests/fixtures/

テストで使う、保存したデータを置きます。

- LLM の抽出の結果は、`extract_<日付>.json`（例 `extract_2026-10-06.json`）として保存し、テストと試しの取り込みで使い回します
- LLM を本物で呼ぶのは、指示文（`backend/prompts/extract.md`）を直したときだけです。チームの全員が同じ文字起こしを何度も取り込むと、費用がその分かかります
- テストと CI では、本物の LLM を呼びません（`tests/conftest.py` が呼べないようにしています）
