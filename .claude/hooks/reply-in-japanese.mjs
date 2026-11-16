// UserPromptSubmit フック：毎回の依頼に「返事は日本語」という事実を1つ添える。
// 外部のパッケージは使わない。何が起きても依頼は止めない（いつも exit 0）。
// 参考：https://code.claude.com/docs/en/hooks#userpromptsubmit-decision-control

const context =
  "この受講生は日本語で読み書きします。返事、説明、確認の質問は日本語で書きます。" +
  "英語のスキルや英語のエラーを読んだあとも、返事は日本語です。" +
  "コード、コマンド、ファイル名、エラーメッセージの引用は、原文のまま書きます。";

function reply() {
  process.stdout.write(
    JSON.stringify({
      hookSpecificOutput: { hookEventName: "UserPromptSubmit", additionalContext: context },
    }),
  );
  process.exit(0);
}

// Claude Code は依頼の情報（JSON）を標準入力に渡す。読み切ってから返す（中身は使わない）
if (process.stdin.isTTY) {
  reply();
} else {
  process.stdin.on("data", () => {});
  process.stdin.on("end", reply);
  process.stdin.on("error", reply);
  setTimeout(reply, 2000); // 入力が閉じられなくても、2秒で返す
}
