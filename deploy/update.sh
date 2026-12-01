#!/usr/bin/env bash
# Pull the latest code, rebuild, restart. Run as root: sudo bash deploy/update.sh
# Running runs are marked "interrupted" by the restart; Continue picks them up.
set -euo pipefail
APP_USER="${APP_USER:-chacha}"
APP_DIR="${APP_DIR:-/home/$APP_USER/agent-orchestra}"
sudo -u "$APP_USER" git -C "$APP_DIR" pull --ff-only
sudo -u "$APP_USER" bash -c "cd '$APP_DIR' && .venv/bin/pip install -q -r requirements.txt -r requirements-studio.txt"
sudo -u "$APP_USER" bash -c "cd '$APP_DIR/web' && npm ci --no-audit --no-fund && npm run build"
systemctl restart chacha-pa
systemctl --no-pager --lines=5 status chacha-pa
