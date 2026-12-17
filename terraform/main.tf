terraform {
  required_version = ">= 1.5.0"

  required_providers {
    aws = {
      source  = "hashicorp/aws"
      version = "~> 6.0"
    }
  }
}

provider "aws" {
  region = "ap-south-1"
}

data "aws_caller_identity" "current" {}

data "aws_instance" "laravel_server" {
  instance_id = "i-05f19c3e8e1debd21"
}

output "aws_account_id" {
  value = data.aws_caller_identity.current.account_id
}

output "ec2_instance_id" {
  value = data.aws_instance.laravel_server.id
}

output "ec2_public_ip" {
  value = data.aws_instance.laravel_server.public_ip
}

output "ec2_instance_type" {
  value = data.aws_instance.laravel_server.instance_type
}

output "ec2_state" {
  value = data.aws_instance.laravel_server.instance_state
}
