# 入口：ALB の1本、HTTP（80番）。URL は ALB の DNS 名（outputs の alb_url）。
# 独自のドメインと HTTPS（ACM の証明書、Route 53）は使わない（ブートキャンプの制約）
resource "aws_lb" "main" {
  name               = "${var.project}-alb"
  load_balancer_type = "application"
  subnets            = aws_subnet.public[*].id
  security_groups    = [aws_security_group.alb.id]
}

# 振り分け先：ECS のタスクの web コンテナ（nginx の80番）。
# /api/v1/health が 200 を返すタスクだけを正常とみなす（nginx と FastAPI の両方が動いていると 200）
resource "aws_lb_target_group" "web" {
  name        = "${var.project}-tg"
  port        = 80
  protocol    = "HTTP"
  target_type = "ip"
  vpc_id      = aws_vpc.main.id

  # 入れ替えのときに、古いタスクの処理中のリクエストを待つ時間（既定は300秒。短くして公開を速くする）
  deregistration_delay = 30

  health_check {
    path                = "/api/v1/health"
    matcher             = "200"
    interval            = 30
    healthy_threshold   = 2
    unhealthy_threshold = 3
  }
}

resource "aws_lb_listener" "http" {
  load_balancer_arn = aws_lb.main.arn
  port              = 80
  protocol          = "HTTP"

  default_action {
    type             = "forward"
    target_group_arn = aws_lb_target_group.web.arn
  }
}
