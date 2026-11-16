# イメージの保管庫。タグはコミットの SHA（:latest は使わない）。scripts/deploy.sh が送る
resource "aws_ecr_repository" "app" {
  for_each = toset(["web", "api"])

  name                 = "${var.project}-${each.key}"
  image_tag_mutability = "MUTABLE"
  force_delete         = true # terraform destroy のとき、中のイメージごと消す
}
