#!/usr/bin/env bash
# Redeploy after a commit.
# Usage (on the VM):
#   sudo bash /opt/agentic-cert/deploy/redeploy.sh
#
# Does: git pull + reinstall deps + restart uvicorn.
# Does not touch the nginx / systemd config.
set -euo pipefail

APP_DIR="/opt/agentic-cert"
APP_USER="web-doc"

log() { printf "\n\033[1;34m[redeploy]\033[0m %s\n" "$*"; }

log "git pull from origin/main"
sudo -u "$APP_USER" git -C "$APP_DIR" fetch origin
BEFORE=$(sudo -u "$APP_USER" git -C "$APP_DIR" rev-parse HEAD)
sudo -u "$APP_USER" git -C "$APP_DIR" reset --hard origin/main
AFTER=$(sudo -u "$APP_USER" git -C "$APP_DIR" rev-parse HEAD)

if [ "$BEFORE" = "$AFTER" ]; then
    log "no new commit (HEAD already at $AFTER)"
else
    log "updated $BEFORE -> $AFTER"
    log "reinstalling dependencies (if changed)"
    sudo -u "$APP_USER" "$APP_DIR/.venv/bin/pip" install --quiet -r "$APP_DIR/requirements.txt"
fi

log "restarting service"
systemctl restart agentic-cert.service
sleep 2
systemctl is-active agentic-cert.service && log "service active"
curl -sf -o /dev/null -w "smoke test HTTP %{http_code}\n" "http://127.0.0.1:8000/" || true
