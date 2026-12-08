output "region" {
  value = var.region
}

output "cluster_name" {
  value = aws_eks_cluster.this.name
}

output "ecr_gateway" {
  value = aws_ecr_repository.gateway.repository_url
}

output "ecr_inference" {
  value = aws_ecr_repository.inference.repository_url
}

output "artifacts_bucket" {
  value = aws_s3_bucket.artifacts.bucket
}

output "mysql_host" {
  value = aws_db_instance.mysql.address
}

output "postgres_host" {
  value = aws_db_instance.postgres.address
}

output "redis_host" {
  value = aws_elasticache_cluster.redis.cache_nodes[0].address
}

output "mysql_password" {
  value     = random_password.mysql.result
  sensitive = true
}

output "postgres_password" {
  value     = random_password.postgres.result
  sensitive = true
}

output "vpc_id" {
  value = aws_vpc.this.id
}
