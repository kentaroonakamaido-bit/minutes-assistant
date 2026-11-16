variable "region" {
  description = "AWS のリージョン"
  type        = string
  default     = "ap-northeast-1" # 東京
}

variable "project" {
  description = "作るものの名前の頭に付ける言葉"
  type        = string
  default     = "minutes"
}

variable "db_instance_class" {
  description = "RDS のインスタンスの大きさ"
  type        = string
  default     = "db.t4g.micro"
}
