# CD（GitHub Actions）から、鍵を置かずに AWS に入るための OIDC の設定（Want の Section 14.3、14.4）。
# ふだんは何も作らない。使うときだけ、下の4つの値を入れて terraform apply する。例：
#   terraform apply -var github_owner=example-team -var github_owner_id=123456 \
#                   -var github_repo=minutes-assistant -var github_repo_id=456789
# id は gh api repos/<owner>/<repo> --jq '.owner.id, .id' で調べる。

variable "github_owner" {
  description = "GitHub の組織の名前（例 example-team）。空なら OIDC の設定を作らない"
  type        = string
  default     = ""
}

variable "github_owner_id" {
  description = "GitHub の組織の id（数字）"
  type        = string
  default     = ""
}

variable "github_repo" {
  description = "チームのリポジトリの名前（例 minutes-assistant）"
  type        = string
  default     = ""
}

variable "github_repo_id" {
  description = "チームのリポジトリの id（数字）"
  type        = string
  default     = ""
}

locals {
  github_oidc = var.github_owner != "" && var.github_repo != ""
}

resource "aws_iam_openid_connect_provider" "github" {
  count          = local.github_oidc ? 1 : 0
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
}

# 信じる相手：このリポジトリの main ブランチのワークフローだけ。
# 2026-07-15 より後に作ったリポジトリは、トークンの sub が「名前@id」の形になる
#   repo:<組織>@<組織の id>/<リポジトリ>@<リポジトリの id>:ref:refs/heads/main
# （それより前に作ったリポジトリは repo:<組織>/<リポジトリ>:ref:refs/heads/main）
data "aws_iam_policy_document" "github_assume" {
  count = local.github_oidc ? 1 : 0

  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]
    principals {
      type        = "Federated"
      identifiers = [aws_iam_openid_connect_provider.github[0].arn]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values   = ["repo:${var.github_owner}@${var.github_owner_id}/${var.github_repo}@${var.github_repo_id}:ref:refs/heads/main"]
    }
  }
}

resource "aws_iam_role" "github_deploy" {
  count              = local.github_oidc ? 1 : 0
  name               = "${var.project}-github-deploy"
  assume_role_policy = data.aws_iam_policy_document.github_assume[0].json
}

# できること：イメージを ECR に送る、タスク定義を登録する、一度きりのタスクとサービスの更新、
# そのログを読む（最小限の権限）
data "aws_iam_policy_document" "github_deploy" {
  count = local.github_oidc ? 1 : 0

  statement {
    actions   = ["ecr:GetAuthorizationToken"]
    resources = ["*"]
  }
  statement {
    actions = [
      "ecr:BatchCheckLayerAvailability",
      "ecr:BatchGetImage",
      "ecr:CompleteLayerUpload",
      "ecr:GetDownloadUrlForLayer",
      "ecr:InitiateLayerUpload",
      "ecr:PutImage",
      "ecr:UploadLayerPart",
    ]
    resources = [for repo in aws_ecr_repository.app : repo.arn]
  }
  statement {
    # タスク定義の登録と読み出しは、相手を絞れない（AWS の決まり）
    actions   = ["ecs:DescribeTaskDefinition", "ecs:RegisterTaskDefinition", "ecs:DescribeTasks"]
    resources = ["*"]
  }
  statement {
    actions   = ["ecs:DescribeServices", "ecs:UpdateService"]
    resources = [aws_ecs_service.api.id]
  }
  statement {
    actions   = ["ecs:RunTask"]
    resources = ["arn:aws:ecs:${var.region}:${data.aws_caller_identity.current.account_id}:task-definition/${var.project}:*"]
  }
  statement {
    actions   = ["iam:PassRole"]
    resources = [aws_iam_role.task_execution.arn]
  }
  statement {
    # 一度きりのタスク（マイグレーション）が失敗したとき、CI がそのログ（/ecs/minutes）を出せるようにする
    actions   = ["logs:GetLogEvents"]
    resources = ["${aws_cloudwatch_log_group.ecs.arn}:*"]
  }
}

resource "aws_iam_role_policy" "github_deploy" {
  count  = local.github_oidc ? 1 : 0
  name   = "deploy"
  role   = aws_iam_role.github_deploy[0].id
  policy = data.aws_iam_policy_document.github_deploy[0].json
}

output "github_deploy_role_arn" {
  description = "CD のワークフローの configure-aws-credentials に渡すロール（OIDC を作ったときだけ）"
  value       = local.github_oidc ? aws_iam_role.github_deploy[0].arn : ""
}
