resource "aws_ecr_repository" "gateway" {
  name         = "${var.name}/gateway"
  force_delete = true
}

resource "aws_ecr_repository" "inference" {
  name         = "${var.name}/inference"
  force_delete = true
}

resource "random_id" "bucket" {
  byte_length = 4
}

resource "aws_s3_bucket" "artifacts" {
  bucket        = "${var.name}-artifacts-${random_id.bucket.hex}"
  force_destroy = true
}
