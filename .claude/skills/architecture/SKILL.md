---
name: architecture
description: "「構成図を描いて」「アーキテクチャを説明して」「担当範囲の図を作って」「処理の流れを図にして」と頼まれたとき（Section 20.1）。Architecture diagram and request flows of the minutes assistant as Mermaid in docs/architecture.md, drawn from the actual repository."
---

# architecture：構成図と処理の流れを、実物から描く

## 最初に呼ぶスキル
- なし。このファイルの決まりだけで、実物（コードと infra/）から Mermaid で描く

## 読むもの
- compose.yaml、infra/*.tf（ALB、ECS、RDS、ECR、SSM、CloudWatch、OIDC）、scripts/deploy.sh、.github/workflows/ci.yml
- backend/app/（main.py、api/、services/、repositories/、models/、llm/）、frontend/src/（routes.tsx、pages/）
- docs/api.md、docs/db.md、docs/team.md（担当表）

## 作るもの
docs/architecture.md。次の4つを入れる。

1. **構成図**（Mermaid の flowchart）：ブラウザ → ALB（HTTP 80）→ ECS のタスク（web：nginx、api：FastAPI）→ RDS（PostgreSQL）。api → Claude の API（タスクのパブリック IP から外へ）。ECR、SSM Parameter Store、CloudWatch Logs、GitHub Actions（CI）。線には流れるもの（HTTP、/api の転送、SQL、秘密の値、ログ、イメージ）を書く
2. **部品の表**：部品、役割、動く場所、関係するファイル
3. **処理の流れ**（Mermaid の sequenceDiagram）：議事録の取り込み → 「抽出する」→ 確認と修正 → 確定（1つのトランザクション）→ タスク一覧。ログイン（JWT を httpOnly の Cookie に入れる）も1つ
4. **担当範囲**（Section 20.1）：自分の機能（A〜D）の画面、API、services、表を、上の図の中で示す

## 手順
1. コードと infra/ を読んで、実際にある部品とつながりだけを書く。ないもの（NAT Gateway、HTTPS など）を足さない。
2. 1枚の図に詰め込みすぎない（部品は10個くらいまで）。
3. 秘密の値の置き場所を書く：手元は backend/.env、本番は SSM Parameter Store（ECS が環境変数で渡す）。ブラウザに届くのは、画面と API の結果だけ。
4. Mermaid が GitHub で表示されることを確かめる。
5. これからの候補（HTTPS、CD、監視の強化など）は、図の外に「これから」として短く書く。

## 確かめること
- 図の部品の名前が、コードと infra/ の名前（minutes-alb、minutes-tg、クラスター minutes、サービス api、minutes-web、minutes-api、/ecs/minutes）と一致している
- どの線にも、流れるものが書いてある
- 秘密の値が、図にも文にも、値として書かれていない
