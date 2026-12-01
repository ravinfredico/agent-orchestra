# Hosting ChaCha PA on a VPS

For: Tencent Cloud, Ubuntu 24.04, 2 GB RAM (works on any Ubuntu 24.04 VPS). About 30 minutes.
You end up with `https://chacha.<your-domain>` that only your email can open, with teams running
around the clock on your Claude plan.

## 0. Before you start: sign-in and terms
- The app never signs in for you. It runs the Claude Code installed on the VPS, signed in by you.
- **Plan login (your choice, 2026-12-01):** Anthropic's support article "Use the Claude Agent SDK with
  your Claude plan" says SDK use draws from your plan limits. That covers you using your own install.
  Anthropic's docs still point **products and services** at API keys, and third-party apps may not
  offer claude.ai login. So: keep it for yourself. If you ever share the app or open it to others,
  put `ANTHROPIC_API_KEY=...` in `.env` and restart. No code change.
- Always-on teams spend your plan limits on every trigger. Keep schedules few and tiers cheap.

## 1. Pick the right region
Claude isn't available in mainland China or Hong Kong. Use a Tencent Cloud region such as
**Jakarta** or **Singapore** (or another supported country). If your server is in a blocked region,
sign-in and every run will fail.

## 2. Tencent Cloud firewall
Lighthouse: instance → **Firewall**. CVM: the instance's **security group**.
- Keep only **TCP 22** (SSH) open. Remove 80, 443, 3389 and 8000 if they are open.
- You don't need any web port: Cloudflare Tunnel connects outwards.
- Prefer SSH keys over passwords (console → SSH keys, bind to the instance).

## 3. Run the setup script
SSH in (`ssh ubuntu@<server-ip>`), then:
```bash
git clone -b feat/chacha-pa https://github.com/ravinfredico/agent-orchestra.git /tmp/chacha
```
```bash
sudo bash /tmp/chacha/deploy/setup-ubuntu.sh
```
It adds 2 GB swap, installs Python, Node 22, ffmpeg and a caption font, creates the `chacha` user,
clones the app to `/home/chacha/agent-orchestra`, builds the web app, installs Claude Code,
writes `.env` with a random `APP_TOKEN`, installs the `chacha-pa` service (127.0.0.1:8000 only),
turns on the firewall (SSH only) and installs `cloudflared`. Safe to run again.

## 4. Sign in to Claude (once)
```bash
sudo -iu chacha claude
```
Type `/login`, choose your Claude plan, open the link on your laptop or phone, paste the code back,
then `/exit`. Check it with `sudo -iu chacha claude -p "say hi"` (one tiny call).

## 5. Start the app
```bash
sudo systemctl start chacha-pa
```
```bash
systemctl status chacha-pa --no-pager
```
Logs: `journalctl -u chacha-pa -f`. Your token: `sudo grep ^APP_TOKEN= /home/chacha/agent-orchestra/.env`.

## 6. Cloudflare Tunnel and Access
You need a domain on Cloudflare (free plan is fine).
1. Log in and create the tunnel:
   ```bash
   sudo cloudflared tunnel login
   ```
   ```bash
   sudo cloudflared tunnel create chacha
   ```
   ```bash
   sudo cloudflared tunnel route dns chacha chacha.<your-domain>
   ```
2. Copy `deploy/cloudflared-config.example.yml` to `/etc/cloudflared/config.yml`, put in the tunnel id
   that `create` printed, and move `~/.cloudflared/<id>.json` (root's home) to `/etc/cloudflared/`.
3. Run it as a service:
   ```bash
   sudo cloudflared service install
   ```
4. **Access (do this before you open the URL):** Cloudflare dashboard → Zero Trust → Access →
   Applications → Add → Self-hosted, domain `chacha.<your-domain>`, policy "Allow", rule
   "Emails: your email". Leave `/api/hooks/*` out only if you use team webhooks from other services
   (add a second Access application for that path with a "Bypass" rule; the hook URL holds its own
   secret).
5. Open `https://chacha.<your-domain>`, pass Cloudflare's email code, then type your `APP_TOKEN` once.

## 7. Settings for a 2 GB server
- In Options, use the **Cheap** preset and **tasks at once: 1 or 2**. Each agent is a Claude Code
  process (about 200 to 300 MB).
- Videos: give the TikTok team the free **`video`** tool (Edge voices + ffmpeg). Remotion needs Shell
  and about 4 GB, so leave it off.
- Push notifications: set `NTFY_TOPIC` and `PUBLIC_URL=https://chacha.<your-domain>` in `.env`, then
  `sudo systemctl restart chacha-pa`.

## Updating
```bash
sudo bash /home/chacha/agent-orchestra/deploy/update.sh
```
A restart marks running runs "interrupted"; Continue picks them up.

## If something goes wrong
| Symptom | Fix |
|---|---|
| Runs fail with a sign-in error | `sudo -iu chacha claude`, then `/login` again. |
| "Refusing to listen ... without APP_TOKEN" | Keep `--host 127.0.0.1` in the service, or set `APP_TOKEN`. |
| Live view stops updating | Check the tunnel: `sudo systemctl status cloudflared`. |
| Out of memory, runs killed | Lower "tasks at once" to 1; check `free -h` shows swap. |
| `video` tool shows "install ffmpeg" | `sudo apt install ffmpeg`, then restart the app. |
| Voiceover errors | The free Edge voice service is unofficial and can change; update with `.venv/bin/pip install -U edge-tts`. |
