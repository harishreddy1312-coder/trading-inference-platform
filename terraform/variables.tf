variable "aws_region" {
  type    = string
  default = "us-east-1"
}

variable "project" {
  type    = string
  default = "tip"
}

variable "kafka_instance_type" {
  type    = string
  default = "kafka.t3.small"
}

variable "redis_node_type" {
  type    = string
  default = "cache.t3.micro"
}

variable "eks_node_instance_type" {
  type    = string
  default = "t3.medium"
}
