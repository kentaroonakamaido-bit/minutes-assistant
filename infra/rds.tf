# データベース：RDS for PostgreSQL 18、db.t4g.micro、シングル AZ。プライベートサブネットに置く
resource "random_password" "db" {
  length  = 32
  special = false # URL（DATABASE_URL）にそのまま入れられる文字だけにする
}

resource "aws_db_subnet_group" "main" {
  name       = "${var.project}-db"
  subnet_ids = aws_subnet.private[*].id
}

resource "aws_db_instance" "main" {
  identifier     = "${var.project}-db"
  engine         = "postgres"
  engine_version = "18"
  instance_class = var.db_instance_class

  allocated_storage = 20
  storage_type      = "gp3"

  db_name  = "training_db"
  username = "postgres"
  password = random_password.db.result

  db_subnet_group_name   = aws_db_subnet_group.main.name
  vpc_security_group_ids = [aws_security_group.rds.id]
  publicly_accessible    = false
  multi_az               = false

  # ブートキャンプ用：自動のバックアップを取らず、消すときに最後のスナップショットも作らない
  backup_retention_period = 0
  skip_final_snapshot     = true
  deletion_protection     = false
  apply_immediately       = true
}
