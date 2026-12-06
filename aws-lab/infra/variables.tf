variable "region" {
  description = "Região obrigatória do AWS Academy Learner Lab."
  type        = string
  default     = "us-east-1"
}

variable "lab_role_arn" {
  description = "ARN da LabRole fornecida pelo AWS Academy."
  type        = string
}

variable "bucket_name" {
  description = "Nome globalmente único do bucket privado do projeto."
  type        = string
}

variable "job_workers" {
  description = "Quantidade de workers G.1X do Glue."
  type        = number
  default     = 5
}
