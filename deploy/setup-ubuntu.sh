#!/usr/bin/env bash
# ChaCha PA on a fresh Ubuntu 24.04 VPS (tested for 2 GB RAM). Run as root, from anywhere:
#   sudo bash deploy/setup-ubuntu.sh
# Safe to run again. It never signs in to Claude and never asks for keys: you do that after (docs/HOSTING.md).
# Settings (optional): APP_USER=chacha  APP_DIR=/home/chacha/agent-orchestra  BRANCH=feat/chacha-pa
#                      REPO=https://github.com/ravinfredico/agent-orchestra.git  SWAP_GB=2
#   TUNNEL=cloudflared (default) or none: none skips cloudflared, for a server that already runs a web
#          server such as Caddy (docs/HOSTING.md, "Caddy instead of Cloudflare").
#   APP_HOST=127.0.0.1 (default). Behind Caddy in Docker use the docker0 address, e.g. APP_HOST=172.17.0.1:
#          the app then listens only there, and ufw lets only Docker networks (172.16.0.0/12) reach port 8000.
set -euo pipefail

APP_USER="${APP_USER:-chacha}"
APP_DIR="${APP_DIR:-/home/$APP_USER/agent-orchestra}"
BRANCH="${BRANCH:-feat/chacha-pa}"
REPO="${REPO:-https://github.com/ravinfredico/agent-orchestra.git}"
SWAP_GB="${SWAP_GB:-2}"
TUNNEL="${TUNNEL:-cloudflared}"
APP_HOST="${APP_HOST:-127.0.0.1}"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

say() { printf '\n== %s\n' "$*"; }
[ "$(id -u)" = 0 ] || { echo "Run as root: sudo bash $0"; exit 1; }

say "Swap (${SWAP_GB} GB): small VPSes run out of memory during builds and renders"
if ! swapon --show | grep -q .; then
  fallocate -l "${SWAP_GB}G" /swapfile && chmod 600 /swapfile && mkswap /swapfile >/dev/null && swapon /swapfile
  grep -q '^/swapfile ' /etc/fstab || echo '/swapfile none swap sw 0 0' >> /etc/fstab
fi

say "System packages: Python, git, ffmpeg (video renders), a caption font, firewall"
export DEBIAN_FRONTEND=noninteractive
apt-get update -q
apt-get install -y -q git curl ca-certificates python3-venv python3-pip python-is-python3 ffmpeg fonts-dejavu-core ufw bubblewrap socat

say "Node.js 22 (builds the web app; Claude Code tools like the browser use npx)"
if ! command -v node >/dev/null || [ "$(node -p 'process.versions.node.split(".")[0]')" -lt 20 ]; then
  curl -fsSL https://deb.nodesource.com/setup_22.x | bash -
  apt-get install -y -q nodejs
fi

say "App user '$APP_USER' (the app never runs as root)"
id "$APP_USER" >/dev/null 2>&1 || adduser --disabled-password --gecos "" "$APP_USER"

say "Code in $APP_DIR (branch $BRANCH)"
if [ ! -d "$APP_DIR/.git" ]; then
  sudo -u "$APP_USER" git clone -b "$BRANCH" "$REPO" "$APP_DIR"
else
  sudo -u "$APP_USER" git -C "$APP_DIR" pull --ff-only || echo "(could not pull; using the code that is there)"
fi

say "Python packages (virtualenv) and the web build"
sudo -u "$APP_USER" bash -c "cd '$APP_DIR' && python3 -m venv .venv && .venv/bin/pip install -q -r requirements.txt -r requirements-studio.txt"
sudo -u "$APP_USER" bash -c "cd '$APP_DIR/web' && npm ci --no-audit --no-fund && npm run build"

say "Claude Code for '$APP_USER' (sign in yourself afterwards; this script never does)"
sudo -iu "$APP_USER" bash -c 'command -v claude >/dev/null || [ -x ~/.local/bin/claude ] || curl -fsSL https://claude.ai/install.sh | bash'

say "Kokoro voice model for natural narration (about 120 MB, once)"
KO=https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files-v1.0
sudo -iu "$APP_USER" bash -c "mkdir -p ~/.cache/chacha/kokoro && cd ~/.cache/chacha/kokoro && for f in kokoro-v1.0.int8.onnx voices-v1.0.bin; do [ -s \$f ] || curl -fsSL -o \$f $KO/\$f; done" || echo "(Kokoro download failed: narration falls back to Edge voices)"

say ".env with a fresh APP_TOKEN (kept if it exists)"
ENV="$APP_DIR/.env"
if [ ! -f "$ENV" ]; then
  sudo -u "$APP_USER" cp "$APP_DIR/.env.example" "$ENV"
  TOKEN="$(python3 -c 'import secrets; print(secrets.token_urlsafe(32))')"
  sed -i "s|^APP_TOKEN=.*|APP_TOKEN=$TOKEN|" "$ENV"
  echo "APP_TOKEN written to $ENV (you type it once on each device)."
fi
chmod 600 "$ENV"
grep -q '^ANTHROPIC_API_KEY=.' "$ENV" && echo "Note: ANTHROPIC_API_KEY is set in .env, so runs bill the API, not your plan."

say "systemd service 'chacha-pa' (listens on $APP_HOST:8000 only)"
sed -e "s|__USER__|$APP_USER|g" -e "s|__DIR__|$APP_DIR|g" -e "s|__HOST__|$APP_HOST|g" \
  "$HERE/chacha-pa.service" > /etc/systemd/system/chacha-pa.service
systemctl daemon-reload
systemctl enable chacha-pa >/dev/null

say "Firewall: SSH, plus 80/443 if a web server already uses them (never closes them)"
ufw allow OpenSSH >/dev/null
if ss -Hltn '( sport = :80 or sport = :443 )' | grep -q . || ufw status | grep -qE '^(80|443)/'; then
  ufw allow 80/tcp >/dev/null; ufw allow 443/tcp >/dev/null; ufw allow 443/udp >/dev/null
  echo "A web server is on 80/443 here: kept them open."
fi
if [ "$APP_HOST" != 127.0.0.1 ]; then
  ufw allow from 172.16.0.0/12 to any port 8000 proto tcp comment 'chacha-pa from Docker only' >/dev/null
  echo "Port 8000: Docker networks only (172.16.0.0/12). Keep it closed in your cloud firewall."
fi
ufw --force enable >/dev/null

if [ "$TUNNEL" = none ]; then
  say "cloudflared: skipped (TUNNEL=none)"
else

say "cloudflared (Cloudflare Tunnel)"
if ! command -v cloudflared >/dev/null; then
  mkdir -p --mode=0755 /usr/share/keyrings
  curl -fsSL https://pkg.cloudflare.com/cloudflare-main.gpg -o /usr/share/keyrings/cloudflare-main.gpg
  echo "deb [signed-by=/usr/share/keyrings/cloudflare-main.gpg] https://pkg.cloudflare.com/cloudflared any main" \
    > /etc/apt/sources.list.d/cloudflared.list
  apt-get update -q && apt-get install -y -q cloudflared
fi
fi

cat <<EOF

Done. Next (docs/HOSTING.md, steps 4 to 6):
  1. Sign in to Claude:     sudo -iu $APP_USER claude      (then /login, open the link, paste the code; /exit)
  2. Start the app:         sudo systemctl start chacha-pa && systemctl status chacha-pa --no-pager
  3. Check it locally:      curl -s http://$APP_HOST:8000/api/status -H "Authorization: Bearer \$(sudo grep ^APP_TOKEN= $ENV | cut -d= -f2)"
  4. Set up the tunnel and Cloudflare Access (docs/HOSTING.md, step 6),
     or Caddy with a password (docs/HOSTING.md, "Caddy instead of Cloudflare").
EOF
