<#
.SYNOPSIS
    Destroys the working layer (infra/terraform/work) and checks that nothing billable is left.

.DESCRIPTION
    End-of-session teardown (docs/adr/0019-srodowisko-efemeryczne-aws.md, docs/aws-konto.md):
      0. export of the deploy agent's deployments.log streams from CloudWatch Logs to
         experiment/data/deployments/<instance_id>.log (ADR-0059),
      1. terraform destroy of work/ (the permanent layer shared/ is never touched),
      2. terraform state list of work/ must be empty,
      3. AWS check by tag Project=devsecops-thesis: no instance that is not terminated,
         no EBS volume, no VPC, no Elastic IP, no cleanup schedule (ADR-0034).
    Exit code 0 only when every check passes. Times are printed for docs/koszty.md and 4.2.

    Run in local PowerShell from the repository root or from infra/terraform. Needs Terraform
    1.17.1, AWS CLI v2 and the named profile of the IAM user terraform.

.EXAMPLE
    .\infra\terraform\teardown.ps1
.EXAMPLE
    .\infra\terraform\teardown.ps1 -AutoApprove
.EXAMPLE
    .\infra\terraform\teardown.ps1 -CheckOnly
#>
[CmdletBinding()]
param(
    [string]$AwsProfile = "devsecops-terraform",
    [string]$Region = "eu-north-1",
    [string]$Project = "devsecops-thesis",
    # Skip the confirmation prompt of terraform destroy.
    [switch]$AutoApprove,
    # Only run the checks (e.g. after the scheduled cleanup or a manual destroy).
    [switch]$CheckOnly
)

$ErrorActionPreference = "Stop"
$workDir = Join-Path $PSScriptRoot "work"
$env:AWS_PROFILE = $AwsProfile
$env:AWS_REGION = $Region
$failures = New-Object System.Collections.Generic.List[string]

function Invoke-Aws {
    param([string[]]$Arguments)
    $output = & aws @Arguments --region $Region --output json
    if ($LASTEXITCODE -ne 0) {
        throw "aws $($Arguments -join ' ') failed with exit code $LASTEXITCODE"
    }
    if ([string]::IsNullOrWhiteSpace(($output -join ""))) { return $null }
    return ($output -join "`n") | ConvertFrom-Json
}

$started = Get-Date
Write-Host "teardown: profile $AwsProfile, region $Region, layer $workDir"

$identity = Invoke-Aws @("sts", "get-caller-identity")
Write-Host "teardown: caller $($identity.Arn)"

# 0. Deployment record of the deploy agent, before its log group goes with the layer
#    (docs/adr/0059-retencja-i-archiwizacja-artefaktow.md). Each instance has its own stream
#    <instance_id>/deployments.log in the host group; the scheduled cleanup removes only the
#    instance, so the streams of earlier instances are still here. A failed export does not stop
#    the teardown: leaving resources running costs more than a missing record.
function Export-DeploymentLog {
    # All outputs: an empty state gives {} with exit code 0, a missing named output an error.
    $outputJson = & terraform "-chdir=$workDir" output -json
    if ($LASTEXITCODE -ne 0) { throw "terraform output failed with exit code $LASTEXITCODE" }
    $outputs = ($outputJson -join "`n") | ConvertFrom-Json
    if ($null -eq $outputs.log_groups) {
        Write-Host "teardown: no log groups in the state of work/, no deployment record to export"
        return
    }
    $hostGroup = $outputs.log_groups.value.host
    $streams = Invoke-Aws @("logs", "describe-log-streams", "--log-group-name", $hostGroup,
        "--query", "logStreams[?ends_with(logStreamName, '/deployments.log')].logStreamName")
    if (@($streams).Count -eq 0) {
        Write-Host "teardown: no deployments.log stream in $hostGroup"
        return
    }
    $outDir = Join-Path (Split-Path $PSScriptRoot -Parent | Split-Path -Parent) "experiment\data\deployments"
    New-Item -ItemType Directory -Force $outDir | Out-Null
    foreach ($stream in @($streams)) {
        $events = Invoke-Aws @("logs", "filter-log-events", "--log-group-name", $hostGroup,
            "--log-stream-names", $stream, "--query", "events[].message")
        $instanceId = $stream.Split("/")[0]
        $file = Join-Path $outDir "$instanceId.log"
        # UTF-8 without BOM and LF line ends, as written on the instance.
        $text = ((@($events) | ForEach-Object { $_.TrimEnd("`r", "`n") }) -join "`n") + "`n"
        [System.IO.File]::WriteAllText($file, $text, (New-Object System.Text.UTF8Encoding $false))
        Write-Host "teardown: $(@($events).Count) deployment record(s) of $instanceId -> $file"
    }
}

# 1. terraform destroy of the working layer.
if (-not $CheckOnly) {
    & terraform "-chdir=$workDir" init -input=false | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "terraform init failed" }

    try {
        Export-DeploymentLog
    } catch {
        Write-Host "teardown: WARNING: deployment record not exported: $_" -ForegroundColor Yellow
    }

    $destroyArgs = @("-chdir=$workDir", "destroy", "-input=false")
    if ($AutoApprove) { $destroyArgs += "-auto-approve" }
    $destroyStarted = Get-Date
    & terraform @destroyArgs
    if ($LASTEXITCODE -ne 0) { throw "terraform destroy failed with exit code $LASTEXITCODE" }
    $destroySeconds = [math]::Round(((Get-Date) - $destroyStarted).TotalSeconds)
    Write-Host "teardown: terraform destroy took $destroySeconds s"
}

# 2. Empty state of the working layer.
$state = & terraform "-chdir=$workDir" state list
if ($LASTEXITCODE -ne 0) { throw "terraform state list failed" }
$state = @($state | Where-Object { -not [string]::IsNullOrWhiteSpace($_) })
if ($state.Count -gt 0) {
    $failures.Add("terraform state of work/ still lists $($state.Count) resource(s): $($state -join ', ')")
}

# 3. Nothing left in AWS. The tag filter also catches resources dropped from the state.
$tagFilter = "Name=tag:Project,Values=$Project"

$instances = Invoke-Aws @("ec2", "describe-instances", "--filters", $tagFilter,
    "Name=instance-state-name,Values=pending,running,shutting-down,stopping,stopped",
    "--query", "Reservations[].Instances[].InstanceId")
if (@($instances).Count -gt 0) { $failures.Add("instances: $(@($instances) -join ', ')") }

$volumes = Invoke-Aws @("ec2", "describe-volumes", "--filters", $tagFilter, "--query", "Volumes[].VolumeId")
if (@($volumes).Count -gt 0) { $failures.Add("EBS volumes: $(@($volumes) -join ', ')") }

$vpcs = Invoke-Aws @("ec2", "describe-vpcs", "--filters", $tagFilter, "--query", "Vpcs[].VpcId")
if (@($vpcs).Count -gt 0) { $failures.Add("VPCs: $(@($vpcs) -join ', ')") }

$addresses = Invoke-Aws @("ec2", "describe-addresses", "--filters", $tagFilter, "--query", "Addresses[].PublicIp")
if (@($addresses).Count -gt 0) { $failures.Add("Elastic IPs: $(@($addresses) -join ', ')") }

$schedules = Invoke-Aws @("scheduler", "list-schedules", "--name-prefix", $Project, "--query", "Schedules[].Name")
if (@($schedules).Count -gt 0) { $failures.Add("schedules: $(@($schedules) -join ', ')") }

$totalSeconds = [math]::Round(((Get-Date) - $started).TotalSeconds)
if ($failures.Count -gt 0) {
    Write-Host "teardown: FAILED after $totalSeconds s, still present:" -ForegroundColor Red
    $failures | ForEach-Object { Write-Host "  - $_" -ForegroundColor Red }
    exit 1
}

Write-Host "teardown: OK after $totalSeconds s: state of work/ empty, no instance, volume, VPC, Elastic IP or schedule tagged Project=$Project" -ForegroundColor Green
Write-Host "teardown: permanent layer (state bucket, IAM users, budgets) is kept until E15-08"
exit 0
