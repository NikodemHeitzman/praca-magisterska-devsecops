output "state_bucket" {
  description = "Name of the Terraform state bucket."
  value       = aws_s3_bucket.state.id
}

output "trail_arn" {
  description = "ARN of the CloudTrail trail (input of aws cloudtrail validate-logs)."
  value       = aws_cloudtrail.main.arn
}

output "trail_bucket" {
  description = "Name of the CloudTrail log bucket."
  value       = aws_s3_bucket.trail.id
}
