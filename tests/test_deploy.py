"""VPS deploy files (docs/HOSTING.md): safe defaults that the guide relies on."""

import subprocess
from pathlib import Path

DEPLOY = Path(__file__).resolve().parents[1] / "deploy"


def test_service_listens_on_loopback_only_and_not_as_root():
    unit = (DEPLOY / "chacha-pa.service").read_text()
    exec_line = next(ln for ln in unit.splitlines() if ln.startswith("ExecStart="))
    assert "--host __HOST__" in exec_line and "--fake" not in exec_line
    assert "User=__USER__" in unit and "User=root" not in unit
    assert "ANTHROPIC_API_KEY" not in unit   # plan login unless the user sets it in .env


def test_setup_script_never_signs_in_or_sets_keys():
    s = (DEPLOY / "setup-ubuntu.sh").read_text()
    assert "ANTHROPIC_API_KEY=" not in s.replace("'^ANTHROPIC_API_KEY=.'", "")
    assert "claude login" not in s and "setup-token" not in s
    assert "ufw --force enable" in s and "ufw allow OpenSSH" in s and "8000/tcp" not in s
    assert "ufw deny" not in s and "ufw delete" not in s and "ufw reset" not in s   # never closes 80/443


def test_app_host_defaults_to_loopback_and_docker_rule_is_narrow():
    s = (DEPLOY / "setup-ubuntu.sh").read_text()
    assert 'APP_HOST="${APP_HOST:-127.0.0.1}"' in s
    assert 's|__HOST__|$APP_HOST|g' in s
    assert "ufw allow from 172.16.0.0/12 to any port 8000 proto tcp" in s
    rule = next(ln for ln in s.splitlines() if "port 8000" in ln and "ufw allow" in ln)
    assert "Anywhere" not in rule and "0.0.0.0" not in rule


def test_cloudflared_can_be_skipped():
    s = (DEPLOY / "setup-ubuntu.sh").read_text()
    assert 'TUNNEL="${TUNNEL:-cloudflared}"' in s and '[ "$TUNNEL" = none ]' in s
    assert "ffmpeg" in s and "swapfile" in s


def test_scripts_parse():
    for f in ("setup-ubuntu.sh", "update.sh"):
        assert subprocess.run(["bash", "-n", str(DEPLOY / f)]).returncode == 0


def test_tunnel_points_at_the_local_app():
    cfg = (DEPLOY / "cloudflared-config.example.yml").read_text()
    assert "service: http://127.0.0.1:8000" in cfg and "http_status:404" in cfg


def test_scripts_install_the_studio_extras():
    for f in ("setup-ubuntu.sh", "update.sh"):
        assert "-r requirements-studio.txt" in (DEPLOY / f).read_text()


def test_setup_installs_the_shell_sandbox():
    # Claude Code's sandbox needs bubblewrap and socat; without them Shell runs unsandboxed (live check 2026-12-01)
    s = (DEPLOY / "setup-ubuntu.sh").read_text()
    assert "bubblewrap" in s and "socat" in s
