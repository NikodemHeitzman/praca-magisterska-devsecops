# CloudWatch Logs of the work layer (E08-02, docs/adr/0058-cloudwatch-logi-i-alarmy.md):
# container logs (Docker awslogs driver), host logs (CloudWatch agent), Session Manager shell
# sessions and rejected VPC traffic. The groups live and die with the work layer, 30 days of
# retention (C3); the lasting audit trail is CloudTrail in the permanent layer (ADR-0057).
# Groups are created here, never by the driver or the agent, so retention is always set and the
# instance role needs no logs:CreateLogGroup. Default CloudWatch Logs encryption, no KMS (C10).

locals {
  # containers:       Docker awslogs driver, one stream per container (user-data.sh, step 2)
  # host:             CloudWatch agent: auth.log, syslog, cloud-init and deploy agent logs (step 9)
  # ssm-sessions:     Session Manager shell sessions (session_preferences below)
  # vpc-flow-rejects: VPC Flow Logs, rejected traffic only (C9)
  # No description tag: CloudWatch Logs tag values reject characters such as parentheses.
  log_groups = toset(["containers", "host", "ssm-sessions", "vpc-flow-rejects"])

  # Groups the instance writes to (the flow logs group is written by the VPC Flow Logs service).
  instance_log_groups = ["containers", "host", "ssm-sessions"]
}

resource "aws_cloudwatch_log_group" "work" {
  for_each = local.log_groups

  name              = "/${var.name_prefix}/${each.key}"
  retention_in_days = var.log_retention_days
}

# Instance role: write to its own groups only. DescribeLogGroups has no resource-level
# permissions; Session Manager uses it to check the group before streaming a session.
data "aws_iam_policy_document" "instance_logs" {
  statement {
    sid = "WriteInstanceLogGroups"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents",
      "logs:DescribeLogStreams",
    ]
    resources = flatten([
      for key in local.instance_log_groups : [
        aws_cloudwatch_log_group.work[key].arn,
        "${aws_cloudwatch_log_group.work[key].arn}:log-stream:*",
      ]
    ])
  }

  statement {
    sid       = "DescribeLogGroups"
    actions   = ["logs:DescribeLogGroups"]
    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "instance_logs" {
  name   = "${var.name_prefix}-instance-logs"
  role   = aws_iam_role.instance.id
  policy = data.aws_iam_policy_document.instance_logs.json
}

# Session Manager preferences: shell sessions are streamed to CloudWatch Logs. Port forwarding
# and SSH sessions are not logged by Session Manager (ADR-0058). The document name is fixed by
# Session Manager; if the console has created it before, import it instead of creating it.
resource "aws_ssm_document" "session_preferences" {
  name            = "SSM-SessionManagerRunShell"
  document_type   = "Session"
  document_format = "JSON"

  content = jsonencode({
    schemaVersion = "1.0"
    description   = "Session Manager preferences of ${var.name_prefix} (ADR-0058, C12)"
    sessionType   = "Standard_Stream"
    inputs = {
      cloudWatchLogGroupName      = aws_cloudwatch_log_group.work["ssm-sessions"].name
      cloudWatchEncryptionEnabled = false
      cloudWatchStreamingEnabled  = true
      s3BucketName                = ""
      s3KeyPrefix                 = ""
      s3EncryptionEnabled         = false
      kmsKeyId                    = ""
      runAsEnabled                = false
      runAsDefaultUser            = ""
      idleSessionTimeout          = "20"
      shellProfile = {
        linux   = ""
        windows = ""
      }
    }
  })
}

# VPC Flow Logs of rejected traffic: probes and connection attempts to closed ports (C9).
data "aws_iam_policy_document" "flow_logs_assume" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["vpc-flow-logs.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
  }
}

resource "aws_iam_role" "flow_logs" {
  name               = "${var.name_prefix}-flow-logs"
  description        = "VPC Flow Logs delivery to CloudWatch Logs"
  assume_role_policy = data.aws_iam_policy_document.flow_logs_assume.json
}

data "aws_iam_policy_document" "flow_logs" {
  statement {
    sid = "WriteFlowLogs"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents",
      "logs:DescribeLogStreams",
    ]
    resources = [
      aws_cloudwatch_log_group.work["vpc-flow-rejects"].arn,
      "${aws_cloudwatch_log_group.work["vpc-flow-rejects"].arn}:log-stream:*",
    ]
  }

  statement {
    sid       = "DescribeLogGroups"
    actions   = ["logs:DescribeLogGroups"]
    resources = ["*"]
  }
}

resource "aws_iam_role_policy" "flow_logs" {
  name   = "${var.name_prefix}-flow-logs"
  role   = aws_iam_role.flow_logs.id
  policy = data.aws_iam_policy_document.flow_logs.json
}

resource "aws_flow_log" "rejects" {
  vpc_id                   = aws_vpc.main.id
  traffic_type             = "REJECT"
  log_destination_type     = "cloud-watch-logs"
  log_destination          = aws_cloudwatch_log_group.work["vpc-flow-rejects"].arn
  iam_role_arn             = aws_iam_role.flow_logs.arn
  max_aggregation_interval = 600

  tags = {
    Name = "${var.name_prefix}-flow-rejects"
  }
}
