# Fails at plan time if the pinned AMI does not exist or is not published by Canonical.
data "aws_ami" "ubuntu" {
  owners = [var.ami_owner]

  filter {
    name   = "image-id"
    values = [var.ami_id]
  }
}

# The deployment settings are prepended as shell assignments instead of using templatefile(),
# so user-data.sh stays a plain bash file that ShellCheck can lint (its own shebang then
# reads as a comment). GHCR tags cannot contain "/", hence exp/variant-a -> exp-variant-a.
locals {
  deploy_tag = replace(var.deploy_branch, "/", "-")
  # Variant B deploys only images with a verified provenance attestation; variant A works as
  # before (ADR-0050, B5: derived from the branch, no separate variable).
  verify_attestation = var.deploy_branch == "exp/variant-b"

  user_data = join("\n", [
    "#!/bin/bash",
    "# Deployment settings rendered by Terraform (infra/terraform/work/ec2.tf, ADR-0033).",
    "IMAGE_REPOSITORY='${var.image_repository}'",
    "DEPLOY_BRANCH='${var.deploy_branch}'",
    "DEPLOY_TAG='${local.deploy_tag}'",
    "VERIFY_ATTESTATION='${local.verify_attestation}'",
    "SOURCE_REPOSITORY='${var.source_repository}'",
    "S3_BUCKET='${aws_s3_bucket.attachments.id}'",
    "AWS_REGION='${var.region}'",
    "CONTAINER_LOG_GROUP='${aws_cloudwatch_log_group.work["containers"].name}'",
    "HOST_LOG_GROUP='${aws_cloudwatch_log_group.work["host"].name}'",
    "DEPLOY_AGENT_GZ_B64='${base64gzip(file("${path.module}/deploy-agent.sh"))}'",
    "VERIFY_GZ_B64='${base64gzip(file("${path.module}/verify-attestation.sh"))}'",
    file("${path.module}/user-data.sh"),
  ])
}

resource "aws_instance" "app" {
  ami                         = data.aws_ami.ubuntu.id
  instance_type               = var.instance_type
  subnet_id                   = aws_subnet.public.id
  vpc_security_group_ids      = [aws_security_group.web.id]
  iam_instance_profile        = aws_iam_instance_profile.instance.name
  associate_public_ip_address = true
  ebs_optimized               = true

  # Detailed monitoring is billed per metric; basic monitoring is enough for an ephemeral host.
  monitoring = false

  # IMDSv2 only. Hop limit 2: the app runs in a Docker bridge network and needs the
  # instance role credentials for S3, which is one network hop more than from the host.
  metadata_options {
    http_endpoint               = "enabled"
    http_tokens                 = "required"
    http_put_response_hop_limit = 2
    instance_metadata_tags      = "disabled"
  }

  root_block_device {
    volume_type           = "gp3"
    volume_size           = var.root_volume_size
    encrypted             = false
    delete_on_termination = true
  }

  # Docker, security updates and hardening on first boot (ADR-0031), then the deploy agent
  # (ADR-0033). A changed script or deploy setting (e.g. deploy_branch) replaces the
  # instance, so every apply starts from the same configuration.
  # Gzip-compressed: with the attestation check of variant B (ADR-0050) the script is above the
  # EC2 limit of 16 KB; cloud-init decompresses gzip user data before running it.
  user_data_base64            = base64gzip(local.user_data)
  user_data_replace_on_change = true

  # check-host.sh and check-deploy.sh find the instance by its Name tag. SkipCleanup=true
  # keeps the instance past its time to live (cleanup.tf, ADR-0034).
  tags = merge(
    { Name = "${var.name_prefix}-app" },
    var.skip_cleanup ? { SkipCleanup = "true" } : {},
  )

  volume_tags = {
    Name = "${var.name_prefix}-app-root"
  }

  # The awslogs driver and the CloudWatch agent write from the first boot (ADR-0058): a
  # container does not start if its log stream cannot be created.
  depends_on = [aws_iam_role_policy.instance_logs]
}
