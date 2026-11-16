# ECS：クラスター minutes、サービス api（Fargate Spot）。
# 1つのタスクに2つのコンテナ：web（nginx。画面を返し、/api を api に回す）と api（FastAPI）
resource "aws_ecs_cluster" "main" {
  name = var.project
}

resource "aws_ecs_cluster_capacity_providers" "main" {
  cluster_name       = aws_ecs_cluster.main.name
  capacity_providers = ["FARGATE", "FARGATE_SPOT"]
}

locals {
  log_options = {
    awslogs-group  = aws_cloudwatch_log_group.ecs.name
    awslogs-region = var.region
  }
}

# タスク定義（どのイメージを、どれだけの CPU とメモリで動かすか）。ファミリーは minutes。
# イメージは仮の init。scripts/deploy.sh が、コミットの SHA のイメージで新しい版（minutes:2、minutes:3 …）を登録して入れ替える
resource "aws_ecs_task_definition" "app" {
  family                   = var.project
  requires_compatibilities = ["FARGATE"]
  network_mode             = "awsvpc"
  cpu                      = 512
  memory                   = 1024
  execution_role_arn       = aws_iam_role.task_execution.arn

  # Graviton（ARM）。Mac（Apple シリコン）でそのまま作ったイメージが動き、x86 より安い
  runtime_platform {
    operating_system_family = "LINUX"
    cpu_architecture        = "ARM64"
  }

  container_definitions = jsonencode([
    {
      name         = "web"
      image        = "${aws_ecr_repository.app["web"].repository_url}:init"
      essential    = true
      portMappings = [{ containerPort = 80, protocol = "tcp" }]
      # 同じタスクの中のコンテナは localhost でつながる（compose では api:8000）
      environment = [{ name = "API_UPSTREAM", value = "localhost:8000" }]
      dependsOn   = [{ containerName = "api", condition = "START" }]
      logConfiguration = {
        logDriver = "awslogs"
        options   = merge(local.log_options, { awslogs-stream-prefix = "web" })
      }
    },
    {
      name         = "api"
      image        = "${aws_ecr_repository.app["api"].repository_url}:init"
      essential    = true
      portMappings = [{ containerPort = 8000, protocol = "tcp" }]
      environment  = [{ name = "APP_ENV", value = "production" }]
      secrets = [
        { name = "DATABASE_URL", valueFrom = "${local.ssm_prefix}/DATABASE_URL" },
        { name = "JWT_SECRET", valueFrom = "${local.ssm_prefix}/JWT_SECRET" },
        { name = "ANTHROPIC_API_KEY", valueFrom = "${local.ssm_prefix}/ANTHROPIC_API_KEY" },
      ]
      logConfiguration = {
        logDriver = "awslogs"
        options   = merge(local.log_options, { awslogs-stream-prefix = "api" })
      }
    },
  ])
}

resource "aws_ecs_service" "api" {
  name            = "api"
  cluster         = aws_ecs_cluster.main.id
  task_definition = aws_ecs_task_definition.app.arn
  # 動かすタスクの数。イメージを送るまで（scripts/deploy.sh を流すまで）は、起動の失敗が続くが、問題ない
  desired_count = 1

  capacity_provider_strategy {
    capacity_provider = "FARGATE_SPOT"
    weight            = 1
  }

  network_configuration {
    subnets          = aws_subnet.public[*].id
    security_groups  = [aws_security_group.ecs.id]
    assign_public_ip = true
  }

  load_balancer {
    target_group_arn = aws_lb_target_group.web.arn
    container_name   = "web"
    container_port   = 80
  }

  health_check_grace_period_seconds = 60

  # 新しいタスクが起動できなかったら、前の版に戻す
  deployment_circuit_breaker {
    enable   = true
    rollback = true
  }

  # deploy.sh（や CD）が登録した新しい版を、terraform apply で元に戻さない
  lifecycle {
    ignore_changes = [task_definition]
  }

  depends_on = [aws_lb_listener.http, aws_ecs_cluster_capacity_providers.main]
}
