# terraform output で見られる値。scripts/deploy.sh もここから読む
output "alb_url" {
  description = "アプリの URL"
  value       = "http://${aws_lb.main.dns_name}"
}

output "region" {
  value = var.region
}

output "cluster_name" {
  value = aws_ecs_cluster.main.name
}

output "service_name" {
  value = aws_ecs_service.api.name
}

output "task_family" {
  value = aws_ecs_task_definition.app.family
}

output "ecr_web_url" {
  value = aws_ecr_repository.app["web"].repository_url
}

output "ecr_api_url" {
  value = aws_ecr_repository.app["api"].repository_url
}

output "public_subnet_ids" {
  description = "一度きりのタスク（初期データ）を動かすサブネット"
  value       = join(",", aws_subnet.public[*].id)
}

output "ecs_security_group_id" {
  value = aws_security_group.ecs.id
}

output "log_group" {
  value = aws_cloudwatch_log_group.ecs.name
}

output "database_url" {
  description = "SSM の /minutes/DATABASE_URL に入れる値（terraform output -raw database_url）"
  value       = "postgresql+psycopg://${aws_db_instance.main.username}:${random_password.db.result}@${aws_db_instance.main.address}:${aws_db_instance.main.port}/${aws_db_instance.main.db_name}"
  sensitive   = true
}
