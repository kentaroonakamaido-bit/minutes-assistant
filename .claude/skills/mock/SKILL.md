---
name: mock
description: "「モックを作って」「画面の見本を作って」「画面の案を見比べたい」「共通のレイアウトを決めて」と頼まれたとき（Section 4.1）。UI mockups and screen prototypes for the minutes assistant as standalone HTML in docs/mock/, compared and agreed by the team."
---

# mock：ブラウザで開ける画面の見本を作り、チームで合意する

## 最初に呼ぶスキル（英語のスキル。Skill ツールで呼ぶ）
1. 最初に Skill ツールで `prototype` を呼ぶ。その中の UI.md の進め方（作りの大きく違う案を2〜3つ作り、`?variant=A` のように切り替えて見比べる）で、画面の案を作る
2. 次に Skill ツールで `frontend-ui-engineering` を呼ぶ。画面の状態（読み込み中、空、エラー）、分かりやすいラベル、キーボードでの操作、文字と背景の濃さの差を当てる

英語のスキルの手順に従いながら、返事と作るものは日本語にする。英語のスキルとこのファイルの決まりが食い違うときは、このファイルを優先する。

### 英語のスキルと違うところ
- 案は、frontend/src のアプリではなく、docs/mock/ の HTML の中に作る（例 `docs/mock/tasks.html?variant=B`）。案を切り替えるバーも、その HTML の中に置く
- prototype の「選ばなかった案を別のブランチに残す」「issue に書く」手順は使わない。決めたこと（どの案を、なぜ選んだか）は、docs/mock/index.html の「合意の記録」に書く
- 色と文字は frontend/src/shared/theme/tokens.ts の値に合わせる（Tailwind や shadcn などは使わない）

## 読むもの
- docs/backlog.md（Scope 1 のストーリーと受け入れ条件）
- docs/rfp.md、samples/（見本の文と名前に使う）
- frontend/src/shared/theme/tokens.ts（色と文字。実装の見た目に近づける）

## 作るもの
docs/mock/ に、1つのファイルだけで開ける HTML（CSS は style タグ、外のライブラリやフォントを読まない）。
- `index.html`：共通のレイアウト（上のバー：議事録タスク抽出アシスタント、議事録の取り込み、タスク一覧、ログインしている人の名前）と、4つの画面へのリンク、合意したことの記録
- `login.html`（/login）、`tasks.html`（/tasks。ログインした直後の画面）、`import.html`（/meetings/new）、`review.html`（/meetings/42。確認と修正）

## このプロジェクトで決まっていること
- URL は frontend/src/routes.tsx と同じにする。画面のファイルは機能ごとに1人が受け持つ（A：LoginPage、B：ImportPage、C：ReviewPage、D：TasksPage）
- 取り込みの画面で保存したら、返ってきた id で確認と修正の画面（/meetings/{id}）へ移る。抽出は、確認と修正の画面の「抽出する」ボタンで始める
- 見本の中身：2026-10-06 のプロダクト定例。決定「アプリ内通知の既読管理は今回やらない」、ToDo「リリースノートの下書き（担当 高橋、期限 10/16）」、未決「通知メールの送信元」。「佐藤さん」だけの ToDo は担当者が空になる
- 確認と修正の画面：「抽出する」を押すと、AI の結果が「下書き」として並び、担当者が空の ToDo には印を付ける。担当者と期限を直し、要らない行を消して「確定する」。確定したあとは直せない
- タスク一覧：担当者別と期限別の切り替え、完了の切り替え、「持ち越しのみ表示」、期限切れの印

## 手順
1. 最初の版は、4つの画面と状態を、ひととおりそろえて作る（一部だけ作り込まない）。
2. 状態は、ボタンか `?state=empty` のような切り替えで見られるようにする：読み込み中、0件、エラー（401、404、409、503）、担当者が空、確定済み。
3. 幅 400px と 1280px の両方で、横にはみ出さないことを確かめる。
4. チームで見比べ、出た直しを1回ずつ反映し、何を変えたかを短く伝える。全員が「これでよい」と言うまで繰り返す。
5. 合意したことを、index.html の「合意の記録」に箇条書きで残す。

## 確かめること
- docs/mock/ の HTML を、ブラウザで直接開くと表示される
- docs/backlog.md の Scope 1 のどのストーリーも、どれかの画面で操作できる
- ボタンと入力欄に、何をするものかが分かる文字がある

## やらないこと
- アプリの本物のコード（frontend/src の下）は書かない
- API やデータベースにつながない
