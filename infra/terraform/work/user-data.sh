#!/bin/bash
# Host bootstrap and hardening for the app instance (ADR-0031) and the pull-model deploy
# agent (ADR-0033).
#
# cloud-init runs this once, as root, on the first boot. Every step checks the current
# state first, so a second run changes nothing and prints "0 change(s)". The idempotency
# test re-runs it through SSM: sudo bash /var/lib/cloud/instance/scripts/part-001
#
# ec2.tf prepends the deployment settings (IMAGE_REPOSITORY, DEPLOY_BRANCH, DEPLOY_TAG,
# VERIFY_ATTESTATION, SOURCE_REPOSITORY, S3_BUCKET, AWS_REGION), the CloudWatch Logs groups
# (CONTAINER_LOG_GROUP, HOST_LOG_GROUP) and the gzipped, base64-encoded deploy-agent.sh and
# verify-attestation.sh (DEPLOY_AGENT_GZ_B64, VERIFY_GZ_B64).
set -euo pipefail
: "${IMAGE_REPOSITORY:?}" "${DEPLOY_BRANCH:?}" "${DEPLOY_TAG:?}" "${VERIFY_ATTESTATION:?}"
: "${SOURCE_REPOSITORY:?}" "${S3_BUCKET:?}" "${AWS_REGION:?}" "${DEPLOY_AGENT_GZ_B64:?}"
: "${VERIFY_GZ_B64:?}" "${CONTAINER_LOG_GROUP:?}" "${HOST_LOG_GROUP:?}"
export DEBIAN_FRONTEND=noninteractive

APP_USER=app
APP_HOME=/opt/app

# GitHub CLI for the attestation check of variant B (ADR-0050). The release tarball is pinned
# by version and SHA-256 (from gh_<version>_checksums.txt of the release); 7 days of release
# age as for the pipeline tools (ADR-0043, H6).
GH_VERSION=2.105.0
GH_SHA256=79e7ab5db738c48777b696e374f8b428f0647debfb424f44d2f426370407fe2f

# CloudWatch agent for host logs (ADR-0058, C11): not in the Ubuntu archive, so the .deb from
# the AWS download bucket is pinned by version and SHA-256. The SHA-256 was taken after a GPG
# check of the package signature against the AWS key (fingerprint in ADR-0058).
CW_AGENT_VERSION=1.300075.0b2061
CW_AGENT_SHA256=7b22430a255ebdeae68398f83b1e36d10194c5dc8824526c0d4f26ce3b6ea696

changes=0
changed() {
  echo "harden: changed: $*"
  changes=$((changes + 1))
}

# apt-daily may hold the dpkg lock right after boot; wait for it instead of failing.
apt_get() {
  apt-get -q -o DPkg::Lock::Timeout=600 "$@"
}

# Writes stdin to a file only when the content differs. Returns 0 when the file changed.
write_if_changed() {
  local path=$1 mode=$2 tmp
  tmp=$(mktemp)
  cat >"$tmp"
  if [[ -f $path ]] && cmp -s "$tmp" "$path"; then
    rm -f "$tmp"
    return 1
  fi
  install -D -m "$mode" "$tmp" "$path"
  rm -f "$tmp"
  return 0
}

# 1. Docker and the compose plugin from the Ubuntu archive (docker-compose-v2 is in universe).
missing=()
for pkg in docker.io docker-compose-v2 unattended-upgrades; do
  if ! dpkg-query -W -f='${Status}' "$pkg" 2>/dev/null | grep -q 'install ok installed'; then
    missing+=("$pkg")
  fi
done
if ((${#missing[@]})); then
  apt_get update
  apt_get install -y --no-install-recommends "${missing[@]}"
  changed "installed ${missing[*]}"
fi

# 2. Docker daemon defaults: container logs to CloudWatch Logs (ADR-0058, C1), one stream per
#    container name, no privilege escalation in containers. Non-blocking mode: when CloudWatch
#    is unreachable the app keeps running and log lines beyond the buffer are dropped. Docker
#    keeps a bounded local cache (dual logging), so `docker logs` still works.
if write_if_changed /etc/docker/daemon.json 0644 <<EOF; then
{
  "log-driver": "awslogs",
  "log-opts": {
    "awslogs-region": "$AWS_REGION",
    "awslogs-group": "$CONTAINER_LOG_GROUP",
    "awslogs-create-group": "false",
    "tag": "{{.Name}}",
    "mode": "non-blocking",
    "max-buffer-size": "4m"
  },
  "no-new-privileges": true
}
EOF
  changed "/etc/docker/daemon.json"
  if systemctl is-active --quiet docker; then
    systemctl restart docker
  fi
fi

if ! systemctl is-enabled --quiet docker || ! systemctl is-active --quiet docker; then
  systemctl enable --now docker
  changed "docker service enabled and started"
fi

# 3. Service user that owns the compose project and .env (E05-07). No login shell.
#    Membership in the docker group is root-equivalent on the host (ADR-0031).
if ! id "$APP_USER" >/dev/null 2>&1; then
  useradd --system --create-home --home-dir "$APP_HOME" --shell /usr/sbin/nologin "$APP_USER"
  changed "user $APP_USER created"
fi
if ! id -nG "$APP_USER" | tr ' ' '\n' | grep -qx docker; then
  usermod -aG docker "$APP_USER"
  changed "user $APP_USER added to docker group"
fi
if [[ $(stat -c '%U:%G %a' "$APP_HOME") != "$APP_USER:$APP_USER 750" ]]; then
  chown "$APP_USER:$APP_USER" "$APP_HOME"
  chmod 0750 "$APP_HOME"
  changed "$APP_HOME owner and mode"
fi

# 4. No SSH server: access is only through SSM (ADR-0024). Ubuntu 24.04 starts sshd through
#    socket activation, so both units are stopped and masked.
for unit in ssh.socket ssh.service; do
  if systemctl list-unit-files "$unit" --no-legend | grep -q .; then
    if [[ $(systemctl is-enabled "$unit" 2>/dev/null || true) != masked ]]; then
      systemctl disable --now "$unit" >/dev/null 2>&1 || true
      systemctl mask "$unit" >/dev/null
      changed "$unit stopped and masked"
    fi
    if systemctl is-active --quiet "$unit"; then
      systemctl stop "$unit"
      changed "$unit stopped"
    fi
  fi
done

# 5. Automatic security updates without automatic reboot. The allowed origins stay at the
#    Ubuntu default in 50unattended-upgrades; this file only makes the schedule explicit.
if write_if_changed /etc/apt/apt.conf.d/20auto-upgrades 0644 <<'EOF'; then
APT::Periodic::Update-Package-Lists "1";
APT::Periodic::Unattended-Upgrade "1";
EOF
  changed "/etc/apt/apt.conf.d/20auto-upgrades"
fi
if write_if_changed /etc/apt/apt.conf.d/52devsecops-unattended-upgrades 0644 <<'EOF'; then
// ADR-0031: the host is ephemeral; patches apply without a reboot.
Unattended-Upgrade::Automatic-Reboot "false";
EOF
  changed "/etc/apt/apt.conf.d/52devsecops-unattended-upgrades"
fi

# 6. No host firewall: the security group is the only filter, because published Docker
#    ports bypass ufw rules (ADR-0031).
if command -v ufw >/dev/null && ufw status | grep -q '^Status: active'; then
  ufw --force disable >/dev/null
  changed "ufw disabled"
fi

# 7. Secrets and settings of the app, generated once and never leaving the instance (ADR-0033).
#    The public address comes from IMDSv2 and is the only allowed CORS origin.
if [[ ! -f $APP_HOME/.env ]]; then
  imds_token=$(curl -fsS -X PUT -H 'X-aws-ec2-metadata-token-ttl-seconds: 60' \
    http://169.254.169.254/latest/api/token)
  imds() {
    curl -fsS -H "X-aws-ec2-metadata-token: $imds_token" "http://169.254.169.254/latest/meta-data/$1"
  }
  public_ip=$(imds public-ipv4)
  public_dns=$(imds public-hostname)
  secret() { openssl rand -hex "$1"; }
  (
    umask 077
    cat >"$APP_HOME/.env" <<EOF
# Generated by user-data.sh on first boot (ADR-0033). Exists only on this instance.
POSTGRES_PASSWORD=$(secret 32)
JWT_SECRET=$(secret 48)
JWT_EXPIRE_MINUTES=30
CORS_ORIGINS=http://$public_dns,http://$public_ip
S3_BUCKET=$S3_BUCKET
AWS_DEFAULT_REGION=$AWS_REGION
LOG_LEVEL=INFO
SEED_ALICE_PASSWORD=$(secret 24)
SEED_BOB_PASSWORD=$(secret 24)
SEED_ADMIN_PASSWORD=$(secret 24)
EOF
  )
  chown "$APP_USER:$APP_USER" "$APP_HOME/.env"
  changed "$APP_HOME/.env generated"
fi

# 8. Deploy agent: tag in GHCR -> digest -> docker compose, about once a minute (ADR-0033).
#    Variant B checks the provenance attestation of each digest first (ADR-0050).
if [[ $VERIFY_ATTESTATION == true ]] &&
  [[ $(/usr/local/bin/gh --version 2>/dev/null | head -n 1) != "gh version $GH_VERSION "* ]]; then
  gh_tmp=$(mktemp -d)
  curl -fsSL --max-time 120 -o "$gh_tmp/gh.tar.gz" \
    "https://github.com/cli/cli/releases/download/v$GH_VERSION/gh_${GH_VERSION}_linux_amd64.tar.gz"
  echo "$GH_SHA256  $gh_tmp/gh.tar.gz" | sha256sum --check --quiet
  tar -xzf "$gh_tmp/gh.tar.gz" -C "$gh_tmp"
  install -m 0755 "$gh_tmp/gh_${GH_VERSION}_linux_amd64/bin/gh" /usr/local/bin/gh
  rm -rf "$gh_tmp"
  changed "gh $GH_VERSION installed"
fi
if write_if_changed /etc/ticketing/deploy.conf 0644 <<EOF; then
IMAGE_REPOSITORY=$IMAGE_REPOSITORY
DEPLOY_BRANCH=$DEPLOY_BRANCH
DEPLOY_TAG=$DEPLOY_TAG
VERIFY_ATTESTATION=$VERIFY_ATTESTATION
SOURCE_REPOSITORY=$SOURCE_REPOSITORY
EOF
  changed "/etc/ticketing/deploy.conf"
fi
if base64 -d <<<"$DEPLOY_AGENT_GZ_B64" | gunzip | write_if_changed /usr/local/bin/ticketing-deploy 0755; then
  changed "/usr/local/bin/ticketing-deploy"
fi
if base64 -d <<<"$VERIFY_GZ_B64" | gunzip | write_if_changed /usr/local/bin/ticketing-verify 0755; then
  changed "/usr/local/bin/ticketing-verify"
fi
if write_if_changed /etc/systemd/system/ticketing-deploy.service 0644 <<EOF; then
[Unit]
Description=Pull-model deploy of the app (ADR-0033)
Requires=docker.service
After=docker.service network-online.target
Wants=network-online.target

[Service]
Type=oneshot
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_HOME
ExecStart=/usr/local/bin/ticketing-deploy
TimeoutStartSec=15min
NoNewPrivileges=yes
PrivateTmp=yes
ProtectSystem=strict
ProtectHome=yes
ReadWritePaths=$APP_HOME
EOF
  changed "/etc/systemd/system/ticketing-deploy.service"
  systemctl daemon-reload
fi
if write_if_changed /etc/systemd/system/ticketing-deploy.timer 0644 <<'EOF'; then
[Unit]
Description=Check GHCR for a new app image about once a minute (ADR-0033)

[Timer]
OnActiveSec=10s
OnUnitInactiveSec=1min
AccuracySec=5s

[Install]
WantedBy=timers.target
EOF
  changed "/etc/systemd/system/ticketing-deploy.timer"
  systemctl daemon-reload
fi
if ! systemctl is-enabled --quiet ticketing-deploy.timer || ! systemctl is-active --quiet ticketing-deploy.timer; then
  systemctl enable --now ticketing-deploy.timer
  changed "ticketing-deploy.timer enabled and started"
fi

# 9. CloudWatch agent: host logs to CloudWatch Logs (ADR-0058, C1, C2). Logs only, no host
#    metrics (custom metrics are billed). Files are read from their beginning, so lines written
#    before the agent starts (e.g. cloud-init output of this script) are sent as well.
if [[ $(dpkg-query -W -f='${Version}' amazon-cloudwatch-agent 2>/dev/null) != "$CW_AGENT_VERSION"* ]]; then
  cw_tmp=$(mktemp -d)
  curl -fsSL --max-time 120 -o "$cw_tmp/amazon-cloudwatch-agent.deb" \
    "https://amazoncloudwatch-agent-$AWS_REGION.s3.$AWS_REGION.amazonaws.com/ubuntu/amd64/$CW_AGENT_VERSION/amazon-cloudwatch-agent.deb"
  echo "$CW_AGENT_SHA256  $cw_tmp/amazon-cloudwatch-agent.deb" | sha256sum --check --quiet
  dpkg -i "$cw_tmp/amazon-cloudwatch-agent.deb"
  rm -rf "$cw_tmp"
  changed "amazon-cloudwatch-agent $CW_AGENT_VERSION installed"
fi
cw_config=/opt/aws/amazon-cloudwatch-agent/etc/devsecops-thesis.json
if write_if_changed "$cw_config" 0644 <<EOF; then
{
  "agent": {
    "region": "$AWS_REGION",
    "run_as_user": "root"
  },
  "logs": {
    "logs_collected": {
      "files": {
        "collect_list": [
          {"file_path": "/var/log/auth.log", "log_group_name": "$HOST_LOG_GROUP", "log_stream_name": "{instance_id}/auth.log", "retention_in_days": -1},
          {"file_path": "/var/log/syslog", "log_group_name": "$HOST_LOG_GROUP", "log_stream_name": "{instance_id}/syslog", "retention_in_days": -1},
          {"file_path": "/var/log/cloud-init-output.log", "log_group_name": "$HOST_LOG_GROUP", "log_stream_name": "{instance_id}/cloud-init-output.log", "retention_in_days": -1},
          {"file_path": "$APP_HOME/state/deployments.log", "log_group_name": "$HOST_LOG_GROUP", "log_stream_name": "{instance_id}/deployments.log", "retention_in_days": -1}
        ]
      }
    }
  }
}
EOF
  changed "$cw_config"
  /opt/aws/amazon-cloudwatch-agent/bin/amazon-cloudwatch-agent-ctl -a fetch-config -m ec2 -s \
    -c "file:$cw_config"
fi
if ! systemctl is-active --quiet amazon-cloudwatch-agent; then
  systemctl enable --now amazon-cloudwatch-agent
  changed "amazon-cloudwatch-agent enabled and started"
fi

echo "harden: done, ${changes} change(s)"
