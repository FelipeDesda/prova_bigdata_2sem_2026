data "aws_s3_bucket" "lake" {
  bucket = var.bucket_name
}

resource "aws_s3_bucket_public_access_block" "lake" {
  bucket                  = data.aws_s3_bucket.lake.id
  block_public_acls       = true
  block_public_policy     = true
  ignore_public_acls      = true
  restrict_public_buckets = true
}

resource "aws_glue_catalog_database" "lake" {
  name = "mercadofacil"
}

resource "aws_glue_job" "etl" {
  name         = "mercadofacil-etl"
  role_arn     = var.lab_role_arn
  glue_version = "4.0"
  worker_type  = "G.1X"
  number_of_workers = var.job_workers
  timeout      = 60
  max_retries  = 0

  command {
    name            = "glueetl"
    script_location = "s3://${var.bucket_name}/scripts/etl.py"
    python_version  = "3"
  }

  default_arguments = {
    "--job-language"                     = "python"
    "--enable-metrics"                   = "true"
    "--enable-continuous-cloudwatch-log" = "true"
    "--INPUT_PREFIX"                     = "s3://${var.bucket_name}/raw/"
    "--OUTPUT_PREFIX"                    = "s3://${var.bucket_name}/"
    "--database"                         = aws_glue_catalog_database.lake.name
  }
}

resource "aws_glue_crawler" "gold" {
  name          = "mercadofacil-gold"
  role          = var.lab_role_arn
  database_name = aws_glue_catalog_database.lake.name
  table_prefix  = "gold_"

  s3_target {
    path = "s3://${var.bucket_name}/gold/"
  }
}
