output "bucket_name" {
  value       = data.aws_s3_bucket.lake.bucket
  description = "Bucket do data lake."
}

output "glue_job_name" {
  value       = aws_glue_job.etl.name
  description = "Nome do job Glue."
}

output "glue_crawler_name" {
  value       = aws_glue_crawler.gold.name
  description = "Nome do crawler da camada gold."
}
