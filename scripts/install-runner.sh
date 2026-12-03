#!/usr/bin/env bash
# Installs a GitHub Actions self-hosted runner on the test VM, for the deploy job.
#
# 1. GitHub -> repository -> Settings -> Actions -> Runners -> New self-hosted runner
#    (Linux, x64) shows a one-time registration token.
# 2. On the VM:  scripts/install-runner.sh <token>
# 3. GitHub -> Settings -> Secrets and variables -> Actions -> Variables:
#    DEPLOY_ENABLED = true
#
# The runner runs as the current user (who must be in the docker group) and as a
# systemd service, so it survives reboots.
set -euo pipefail

TOKEN="${1:?usage: $0 <registration-token>}"
REPO_URL="${REPO_URL:-https://github.com/usheydudhdyudi55434-png/qaldyk-server}"
RUNNER_DIR="${RUNNER_DIR:-$HOME/actions-runner}"
LABELS="qaldyk-vm"

# Ansible is what the deploy job calls
if ! command -v ansible-playbook >/dev/null; then
  sudo apt-get update
  sudo apt-get install -y ansible-core
fi

mkdir -p "$RUNNER_DIR"
cd "$RUNNER_DIR"

if [ ! -x ./config.sh ]; then
  version=$(curl -fsSL https://api.github.com/repos/actions/runner/releases/latest \
    | python3 -c 'import json,sys; print(json.load(sys.stdin)["tag_name"].lstrip("v"))')
  archive="actions-runner-linux-x64-${version}.tar.gz"
  curl -fsSLO "https://github.com/actions/runner/releases/download/v${version}/${archive}"
  tar xzf "$archive"
  rm "$archive"
fi

./config.sh --unattended --replace \
  --url "$REPO_URL" \
  --token "$TOKEN" \
  --name "$(hostname)" \
  --labels "$LABELS"

sudo ./svc.sh install "$USER"
sudo ./svc.sh start
sudo ./svc.sh status --no-pager | head -n 5
