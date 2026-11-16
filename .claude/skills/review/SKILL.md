---
name: review
description: "「レビューして」「プルリクエストを見て」「マージしてよいか見て」「レビューのコメントを書いて」と頼まれたとき（Section 2.4、15.2、15.3）。Code review of a pull request for the minutes assistant: drafts comments on requirements, tests, authorization, secrets and readability."
---

# review：プルリクエストを読んで、レビューのコメントの下書きを作る

## 最初に呼ぶスキル（英語のスキル。Skill ツールで呼ぶ）
1. 最初に Skill ツールで `code-review-and-quality` を呼ぶ。5つの観点で見る進め方と、重さの付け方に従う
2. 次に Skill ツールで `security-and-hardening` を呼ぶ。認可の漏れ、秘密の値、入力の確かめを見る
3. 続けて、毎回 Skill ツールで `git-workflow-and-versioning` を呼ぶ（必要かどうかを考えずに、必ず呼ぶ）。コミットの分け方、ブランチ、main との差、コンフリクトを見る

英語のスキルの手順に従いながら、返事と作るものは日本語にする。英語のスキルとこのファイルの決まりが食い違うときは、このファイルを優先する。

### 英語のスキルと違うところ
- 重さの印は、日本語の見出しで分ける。Critical と、印の無いもの（Required）は「必ず直すこと」、Optional と Nit は「直すとよいこと」
- コメントは GitHub に送らず、チャットに下書きとして出す（送るのも、承認とマージも、人がする）
- コミットメッセージは日本語。リリースのタグ、CHANGELOG、worktree は、このスプリントでは使わない

## 読むもの
- プルリクエストの説明と差分（読むだけ）：
  - gh（GitHub CLI）があれば `gh pr view <番号>`、`gh pr diff <番号>`
  - gh が無ければ `git fetch origin pull/<番号>/head:pr-<番号>` のあと `git diff main...pr-<番号>`（その前に、手元の main を最新にしておく：`git switch main` → `git pull`）
  - プルリクエストがまだ無いブランチ（Section 15.2 で見せ合うとき）は、`git fetch origin <ブランチ>` のあと `git diff main...origin/<ブランチ>`（例 `git fetch origin feature/tasks-carryover` → `git diff main...origin/feature/tasks-carryover`）
  - 自分のブランチを見るときは `git diff main...HEAD`
- 人のブランチを手元で動かして確かめるときは、`git switch pr-<番号>` のあと `./scripts/reset-db.sh`（マイグレーションが違うと、手元の DB が合わなくなるため）。終わったら自分のブランチに戻し、もう一度 `./scripts/reset-db.sh`
- 関係するストーリーの受け入れ条件（docs/backlog.md）、API の約束（docs/api.md、backend/openapi.json）、表（docs/db.md）

## 作るもの
レビューのコメントの下書き。チャットに出すだけで、GitHub には送らない（送るのは人）。

```markdown
## まとめ
（承認してよいか、直してからか。1〜2文）

## 必ず直すこと
- backend/app/services/task_service.py:42 参加していないシリーズのタスクも返っています。require_series_member を通してください

## 直すとよいこと
- …

## 質問
- …

## よいところ
- …
```

## 見る観点（このプロジェクトの決まり）
1. **要件**：受け入れ条件を満たしているか。満たしていない条件はどれか
2. **テスト**：先に書いたテストがあるか。失敗する場合（401、404、409、422）もあるか。テストのファイルを、通すために書き換えていないか。本物の LLM を呼んでいないか
3. **認可**：参加者でない会議・シリーズ・タスクに 404 を返すか（require_series_member を通っているか）。ほかの人のデータが一覧に混ざらないか
4. **秘密の値**：.env の値、API キー、パスワードが、コード、コミット、ログに入っていないか。ログに文字起こしの本文や個人情報を出していないか。VITE_ で始まる名前に秘密を入れていないか
5. **読みやすさ**：endpoints → services → repositories の3層か。名前が CLAUDE.md の「決まった名前」と同じか。同じ処理が重なっていないか
6. **約束**：API を変えたのに openapi.json と generated.ts を作り直していない（CI の「最新か」の確かめが赤）、マイグレーションの head が2つある（`uv run alembic heads` が2行。直し方は `uv run alembic merge heads -m "merge heads"`）、ほかの人の持ち物のファイル（router.py、tests/conftest.py など。docs/team.md）を変えている、などがないか
7. **保存**：書き込むサービスの最後に `await self.db.commit()` があるか（無いと、テストは通っても本物のアプリでは保存されない）。`async with db.begin():` を使っていないか

## 場面ごとの使い方
- Section 2.4・2.5（最初のプルリクエスト）：小さな差分で、頼み方と受け方を練習する
- Section 15.2（機能を見せ合う）：動くところを見たあと、受け入れ条件と認可を中心に見る
- Section 15.3（マージしてつなぐ）：コンフリクトを直したあとの差分を見て、ほかの人の機能を壊していないかを確かめる

## やらないこと
- 自分の判断でコメントを GitHub に送ったり、承認したり、マージしたりしない
- 好みの違い（書き方の細かい違い）を「必ず直すこと」に入れない
- 相手を責める書き方をしない。何が困るかと、直し方の案を一緒に書く
