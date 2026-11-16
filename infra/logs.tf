# ログ：web と api のコンテナが標準出力に書いたものは、ここ（CloudWatch Logs）に集まる
resource "aws_cloudwatch_log_group" "ecs" {
  name              = "/ecs/${var.project}"
  retention_in_days = 7
}
