# Terraform と、使うプロバイダ（AWS、乱数）の版
terraform {
  required_version = ">= 1.10"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.73"
    }
    random = {
      source  = "hashicorp/random"
      version = "~> 3.9"
    }
  }
  # state（作ったものの記録）は、この PC の infra/terraform.tfstate に置く。DB のパスワードが入るので Git に入れない
}

provider "aws" {
  region = var.region

  default_tags {
    tags = { Project = var.project }
  }
}
