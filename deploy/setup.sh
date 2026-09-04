#!/usr/bin/env bash
# Setup one-shot per la VM SESAR Lab (Ubuntu).
# Usage (sulla VM):
#   sudo bash deploy/setup.sh
#
# Idempotente: rilanciabile per aggiornare configurazioni.
set -euo pipefail

REPO_URL="https://github.com/Mic52M/agentic-certification-prototype.git"
APP_DIR="/opt/agentic-cert"
APP_USER="web-doc"
APP_PORT=8000
NGINX_PORT=80

log() { printf "\n\033[1;34m[setup]\033[0m %s\n" "$*"; }

# --- 1. sistema
log "aggiorno indice apt e installo pacchetti"
export DEBIAN_FRONTEND=noninteractive
apt-get update -qq
apt-get install -y -qq python3-venv python3-pip nginx git curl

# --- 2. clone / update repo
if [ ! -d "$APP_DIR/.git" ]; then
    log "clone repo in $APP_DIR"
    mkdir -p "$APP_DIR"
    chown "$APP_USER:$APP_USER" "$APP_DIR"
    sudo -u "$APP_USER" git clone "$REPO_URL" "$APP_DIR"
else
    log "repo già presente, faccio pull"
    sudo -u "$APP_USER" git -C "$APP_DIR" fetch origin
    sudo -u "$APP_USER" git -C "$APP_DIR" reset --hard origin/main
fi

# --- 3. venv + deps
log "creo/aggiorno venv"
if [ ! -d "$APP_DIR/.venv" ]; then
    sudo -u "$APP_USER" python3 -m venv "$APP_DIR/.venv"
fi
sudo -u "$APP_USER" "$APP_DIR/.venv/bin/pip" install --quiet --upgrade pip
sudo -u "$APP_USER" "$APP_DIR/.venv/bin/pip" install --quiet -r "$APP_DIR/requirements.txt"
sudo -u "$APP_USER" "$APP_DIR/.venv/bin/pip" install --quiet uvicorn

# --- 4. systemd service
log "scrivo /etc/systemd/system/agentic-cert.service"
cat > /etc/systemd/system/agentic-cert.service <<EOF
[Unit]
Description=Agentic Certification Prototype · dashboard
After=network.target

[Service]
Type=simple
User=$APP_USER
Group=$APP_USER
WorkingDirectory=$APP_DIR
Environment=PYTHONUNBUFFERED=1
ExecStart=$APP_DIR/.venv/bin/uvicorn webapp.server:app --host 127.0.0.1 --port $APP_PORT --log-level warning
Restart=on-failure
RestartSec=3

[Install]
WantedBy=multi-user.target
EOF

# --- 5. nginx reverse proxy
log "configuro nginx reverse proxy porta $NGINX_PORT -> 127.0.0.1:$APP_PORT"
cat > /etc/nginx/sites-available/agentic-cert <<EOF
server {
    listen $NGINX_PORT default_server;
    listen [::]:$NGINX_PORT default_server;
    server_name _;

    client_max_body_size 20M;

    location / {
        proxy_pass http://127.0.0.1:$APP_PORT;
        proxy_http_version 1.1;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
        proxy_set_header X-Forwarded-For \$proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto \$scheme;
        proxy_read_timeout 300s;
        proxy_send_timeout 300s;
    }
}
EOF
ln -sf /etc/nginx/sites-available/agentic-cert /etc/nginx/sites-enabled/agentic-cert
rm -f /etc/nginx/sites-enabled/default
nginx -t

# --- 6. avvio servizi
log "abilito e avvio servizi"
systemctl daemon-reload
systemctl enable --now agentic-cert.service
systemctl restart agentic-cert.service
systemctl enable --now nginx
systemctl restart nginx

# --- 7. smoke test
sleep 2
log "smoke test locale"
curl -sf -o /dev/null -w "app locale (127.0.0.1:$APP_PORT) · HTTP %{http_code}\n" "http://127.0.0.1:$APP_PORT/" || true
curl -sf -o /dev/null -w "nginx locale (127.0.0.1:$NGINX_PORT) · HTTP %{http_code}\n" "http://127.0.0.1:$NGINX_PORT/" || true

log "setup completato. Dashboard raggiungibile via VPN su http://172.20.28.40/"
