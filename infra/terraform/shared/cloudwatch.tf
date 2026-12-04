# CloudWatch for the CloudTrail trail (E08-02, docs/adr/0058-cloudwatch-logi-i-alarmy.md):
# the trail also delivers to a log group, metric filters count four classes of management events
# (Security Hub controls CloudWatch.1, .2, .4 and .5, from the CIS AWS Foundations Benchmark)
# and alarms on those metrics notify the author through SNS e-mail.
# Permanent layer: the alarms watch the account also between work sessions.

locals {
  metric_namespace = "DevSecOpsThesis/CloudTrail"

  # Filter patterns of the Security Hub controls, see the ADR for the source. The unauthorized
  # API calls filter also skips denials by the account SCP (ADR-0058, C6): the console and tools
  # probe blocked Regions and services all the time. Events without errorMessage still count.
  trail_alarms = {
    root-usage = {
      control     = "CloudWatch.1"
      description = "Root user activity"
      pattern     = "{ $.userIdentity.type = \"Root\" && $.userIdentity.invokedBy NOT EXISTS && $.eventType != \"AwsServiceEvent\" }"
      threshold   = 1
    }
    unauthorized-api-calls = {
      control     = "CloudWatch.2"
      description = "Unauthorized API calls, excluding service control policy denials"
      pattern     = "{ (($.errorCode = \"*UnauthorizedOperation\") || ($.errorCode = \"AccessDenied*\")) && (($.errorMessage NOT EXISTS) || ($.errorMessage != \"*service control policy*\")) }"
      threshold   = var.unauthorized_calls_threshold
    }
    iam-policy-changes = {
      control     = "CloudWatch.4"
      description = "IAM policy changes"
      pattern     = "{ ($.eventSource = \"iam.amazonaws.com\") && (($.eventName = \"DeleteGroupPolicy\") || ($.eventName = \"DeleteRolePolicy\") || ($.eventName = \"DeleteUserPolicy\") || ($.eventName = \"PutGroupPolicy\") || ($.eventName = \"PutRolePolicy\") || ($.eventName = \"PutUserPolicy\") || ($.eventName = \"CreatePolicy\") || ($.eventName = \"DeletePolicy\") || ($.eventName = \"CreatePolicyVersion\") || ($.eventName = \"DeletePolicyVersion\") || ($.eventName = \"AttachRolePolicy\") || ($.eventName = \"DetachRolePolicy\") || ($.eventName = \"AttachUserPolicy\") || ($.eventName = \"DetachUserPolicy\") || ($.eventName = \"AttachGroupPolicy\") || ($.eventName = \"DetachGroupPolicy\")) }"
      threshold   = 1
    }
    trail-changes = {
      control     = "CloudWatch.5"
      description = "CloudTrail configuration changes"
      pattern     = "{ ($.eventName = \"CreateTrail\") || ($.eventName = \"UpdateTrail\") || ($.eventName = \"DeleteTrail\") || ($.eventName = \"StartLogging\") || ($.eventName = \"StopLogging\") }"
      threshold   = 1
    }
  }
}

# Trail events in CloudWatch Logs: only for the alarms and for Logs Insights queries; the full
# copy stays in S3 without expiry (ADR-0057, T5), so 30 days are enough (ADR-0058, C7).
# Default CloudWatch Logs encryption, no customer managed KMS key (ADR-0058, C10).
resource "aws_cloudwatch_log_group" "trail" {
  name              = "/${var.name_prefix}/cloudtrail"
  retention_in_days = var.trail_log_retention_days
}

# Role CloudTrail assumes to write to the log group; the trust is limited to this trail
# (confused deputy protection), the policy to the streams CloudTrail creates.
data "aws_iam_policy_document" "trail_logs_assume" {
  statement {
    actions = ["sts:AssumeRole"]

    principals {
      type        = "Service"
      identifiers = ["cloudtrail.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceArn"
      values   = [local.trail_arn]
    }
  }
}

resource "aws_iam_role" "trail_logs" {
  name               = "${var.name_prefix}-cloudtrail-logs"
  description        = "CloudTrail delivery of ${var.trail_name} to CloudWatch Logs"
  assume_role_policy = data.aws_iam_policy_document.trail_logs_assume.json
}

data "aws_iam_policy_document" "trail_logs" {
  statement {
    sid = "TrailLogStreams"
    actions = [
      "logs:CreateLogStream",
      "logs:PutLogEvents",
    ]
    resources = [
      "${aws_cloudwatch_log_group.trail.arn}:log-stream:${data.aws_caller_identity.current.account_id}_CloudTrail_*",
    ]
  }
}

resource "aws_iam_role_policy" "trail_logs" {
  name   = "${var.name_prefix}-cloudtrail-logs"
  role   = aws_iam_role.trail_logs.id
  policy = data.aws_iam_policy_document.trail_logs.json
}

# Alarm notifications: one SNS topic, e-mail subscription only when alarm_email is set
# (terraform.tfvars, ignored by git: the repository is public). The subscription stays
# "pending confirmation" until the author clicks the link in the e-mail.
resource "aws_sns_topic" "alarms" {
  name = "${var.name_prefix}-alarms"
}

data "aws_iam_policy_document" "alarms_topic" {
  statement {
    sid       = "CloudWatchAlarmsPublish"
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.alarms.arn]

    principals {
      type        = "Service"
      identifiers = ["cloudwatch.amazonaws.com"]
    }

    condition {
      test     = "StringEquals"
      variable = "aws:SourceAccount"
      values   = [data.aws_caller_identity.current.account_id]
    }
  }

  statement {
    sid = "AccountManage"
    actions = [
      "sns:GetTopicAttributes",
      "sns:SetTopicAttributes",
      "sns:Subscribe",
      "sns:ListSubscriptionsByTopic",
      "sns:Publish",
    ]
    resources = [aws_sns_topic.alarms.arn]

    principals {
      type        = "AWS"
      identifiers = ["arn:${data.aws_partition.current.partition}:iam::${data.aws_caller_identity.current.account_id}:root"]
    }
  }

  statement {
    sid       = "DenyInsecureTransport"
    effect    = "Deny"
    actions   = ["sns:Publish"]
    resources = [aws_sns_topic.alarms.arn]

    principals {
      type        = "*"
      identifiers = ["*"]
    }

    condition {
      test     = "Bool"
      variable = "aws:SecureTransport"
      values   = ["false"]
    }
  }
}

resource "aws_sns_topic_policy" "alarms" {
  arn    = aws_sns_topic.alarms.arn
  policy = data.aws_iam_policy_document.alarms_topic.json
}

resource "aws_sns_topic_subscription" "alarms_email" {
  count = var.alarm_email == null ? 0 : 1

  topic_arn = aws_sns_topic.alarms.arn
  protocol  = "email"
  endpoint  = var.alarm_email
}

resource "aws_cloudwatch_log_metric_filter" "trail" {
  for_each = local.trail_alarms

  name           = "${var.name_prefix}-${each.key}"
  log_group_name = aws_cloudwatch_log_group.trail.name
  pattern        = each.value.pattern

  metric_transformation {
    name      = each.key
    namespace = local.metric_namespace
    value     = "1"
  }
}

# One evaluation period of 5 minutes; missing data means no matching event, so it is not
# breaching. Trail events reach the log group about 5 minutes after the call (not guaranteed),
# so an alarm fires minutes, not seconds, after the event (ADR-0058).
resource "aws_cloudwatch_metric_alarm" "trail" {
  for_each = local.trail_alarms

  alarm_name        = "${var.name_prefix}-${each.key}"
  alarm_description = "${each.value.description} (${each.value.control}, ADR-0058)"

  namespace           = local.metric_namespace
  metric_name         = aws_cloudwatch_log_metric_filter.trail[each.key].metric_transformation[0].name
  statistic           = "Sum"
  period              = 300
  evaluation_periods  = 1
  comparison_operator = "GreaterThanOrEqualToThreshold"
  threshold           = each.value.threshold
  treat_missing_data  = "notBreaching"

  alarm_actions = [aws_sns_topic.alarms.arn]
  ok_actions    = [aws_sns_topic.alarms.arn]
}
