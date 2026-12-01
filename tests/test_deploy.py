"""VPS deploy files (docs/HOSTING.md): safe defaults that the guide relies on."""

import subprocess
from pathlib import Path

DEPLOY = Path(__file__).resolve().parents[1] / "deploy"


def test_service_listens_on_loopback_only_and_not_as_root():
    unit = (DEPLOY / "chacha-pa.service").read_text()
    exec_line = next(ln for ln in unit.splitlines() if ln.startswith("ExecStart="))
    assert "--host 127.0.0.1" in exec_line and "--fake" not in exec_line
    assert "User=__USER__" in unit and "User=root" not in unit
    assert "ANTHROPIC_API_KEY" not in unit   # plan login unless the user sets it in .env


def test_setup_script_never_signs_in_or_sets_keys():
    s = (DEPLOY / "setup-ubuntu.sh").read_text()
    assert "ANTHROPIC_API_KEY=" not in s.replace("'^ANTHROPIC_API_KEY=.'", "")
    assert "claude login" not in s and "setup-token" not in s
    assert "ufw --force enable" in s and "ufw allow OpenSSH" in s and "8000/tcp" not in s
    assert "ffmpeg" in s and "swapfile" in s


def test_scripts_parse():
    for f in ("setup-ubuntu.sh", "update.sh"):
        assert subprocess.run(["bash", "-n", str(DEPLOY / f)]).returncode == 0


def test_tunnel_points_at_the_local_app():
    cfg = (DEPLOY / "cloudflared-config.example.yml").read_text()
    assert "service: http://127.0.0.1:8000" in cfg and "http_status:404" in cfg
