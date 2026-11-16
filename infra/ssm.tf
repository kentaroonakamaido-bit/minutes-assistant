# 秘密の値（SSM Parameter Store の SecureString）。ECS がタスクの起動時に、環境変数として api コンテナに渡す。
#   /minutes/DATABASE_URL       terraform output -raw database_url の値
#   /minutes/JWT_SECRET         openssl rand -hex 32 で作った値
#   /minutes/ANTHROPIC_API_KEY  チームで1本に決めたキー
# 値は、terraform apply のあとで、代表が aws ssm put-parameter で入れる（.claude/skills/deploy の手順）。
# 値を Terraform のファイルや state に入れないため、ここでは名前（ARN）だけを決める
data "aws_caller_identity" "current" {}

locals {
  ssm_prefix = "arn:aws:ssm:${var.region}:${data.aws_caller_identity.current.account_id}:parameter/${var.project}"
}
