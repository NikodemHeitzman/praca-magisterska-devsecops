variable "region" {
  description = "AWS region (docs/adr/0030-region-aws-eu-north-1.md)."
  type        = string
  default     = "eu-north-1"
}

variable "owner" {
  description = "Value of the Owner tag: GitHub login of the thesis author."
  type        = string
  default     = "NikodemHeitzman"
}

variable "state_bucket_name" {
  description = "Globally unique name of the Terraform state bucket; must match the bucket in backend.tf of both layers."
  type        = string
  default     = "devsecops-thesis-tfstate-7602609f"
}

variable "trail_name" {
  description = "Name of the CloudTrail trail (docs/adr/0057-cloudtrail-trail-zdarzen-zarzadczych.md)."
  type        = string
  default     = "devsecops-thesis-trail"
}

variable "trail_bucket_name" {
  description = "Globally unique name of the CloudTrail log bucket (same random suffix as the state bucket)."
  type        = string
  default     = "devsecops-thesis-cloudtrail-7602609f"
}

variable "state_noncurrent_days" {
  description = "Days after which noncurrent versions of state objects are deleted."
  type        = number
  default     = 90
}

variable "name_prefix" {
  description = "Prefix of resource names; the IAM policy of the terraform user is scoped to it (docs/adr/0029-uprawnienia-uzytkownika-terraform.md)."
  type        = string
  default     = "devsecops-thesis"
}

variable "trail_log_retention_days" {
  description = "Retention of the trail log group in CloudWatch Logs; the full copy stays in S3 (docs/adr/0058-cloudwatch-logi-i-alarmy.md, C7)."
  type        = number
  default     = 30
}

variable "alarm_email" {
  description = "E-mail address subscribed to the alarm topic. Set it only in terraform.tfvars (ignored by git): the repository is public. Null: no subscription."
  type        = string
  default     = null
}

variable "unauthorized_calls_threshold" {
  description = "Unauthorized API calls (SCP denials excluded) in 5 minutes that trigger the alarm (docs/adr/0058-cloudwatch-logi-i-alarmy.md, C6)."
  type        = number
  default     = 5
}
