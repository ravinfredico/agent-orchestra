"""Studio API (M11) in demo mode: scripted Claude, silent voice, real ffmpeg when installed. Offline."""

import shutil
import time
from types import SimpleNamespace

import pytest
from fastapi.testclient import TestClient

from server.app import create_app
from server.runs import RunManager
from server.studio_api import StudioRunner, make_ask
from studio.store import Studio

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.delenv("APP_TOKEN", raising=False)
    mgr = RunManager(tmp_path / "runs", fake_mode=True, fake_delay=0.0)
    with TestClient(create_app(mgr, web_dist=tmp_path / "nodist", schedule=False)) as c:
        yield c


def wait_job(c, job_id, timeout=60):
    end = time.time() + timeout
    while time.time() < end:
        job = next(j for j in c.get("/api/studio").json()["jobs"] if j["id"] == job_id)
        if job["status"] not in ("queued", "running"):
            return job
        time.sleep(0.1)
    raise AssertionError("job didn't finish")


def test_home_lists_builtin_styles_and_empty_stats(client):
    home = client.get("/api/studio").json()
    assert {"listicle", "pov", "myth-vs-fact", "story"} <= {s["id"] for s in home["styles"]}
    assert home["stats"]["ready"] == 0 and len(home["stats"]["days"]) == 7 and home["videos"] == []


def test_make_videos_validates_input(client):
    assert client.post("/api/studio/jobs", json={"topic": " ", "count": 2}).status_code == 400
    assert client.post("/api/studio/jobs", json={"topic": "x", "style": "nope"}).status_code == 400


@needs_ffmpeg
def test_make_videos_end_to_end(client):
    r = client.post("/api/studio/jobs", json={"topic": "cheap eats near campus", "count": 2, "style": "listicle"})
    assert r.status_code == 201 and r.json()["status"] == "queued"
    job = wait_job(client, r.json()["id"])
    assert job["status"] == "done" and job["progress"] == {"scripts": 2, "voiced": 2, "rendered": 2, "total": 2}
    home = client.get("/api/studio").json()
    v = home["videos"][0]
    assert v["video"] and v["voice"].startswith("en-US") and home["stats"]["ready"] == 2 and home["stats"]["made_week"] == 2
    mp4 = client.get(f"/api/studio/videos/{v['job_id']}/{v['name']}.mp4")
    assert mp4.status_code == 200 and mp4.headers["content-type"] == "video/mp4"
    assert client.post(f"/api/studio/videos/{v['job_id']}/{v['name']}/posted", json={"posted": True}).json()["posted_at"]
    assert client.get("/api/studio").json()["stats"]["posted_week"] == 1
    assert client.post(f"/api/studio/videos/{v['job_id']}/nope/posted", json={}).status_code == 404
    assert client.get(f"/api/studio/videos/{v['job_id']}/nope.mp4").status_code == 404
    assert client.post(f"/api/studio/jobs/{job['id']}/retry").status_code == 409


def test_styles_upload_link_guide_and_learn(client):
    s = client.post("/api/studio/styles", json={"name": "Kos tours"}).json()
    assert s["id"] == "kos-tours" and s["status"] == "empty"
    assert client.post(f"/api/studio/styles/{s['id']}/learn").status_code == 400
    up = client.post(f"/api/studio/styles/{s['id']}/examples", content=b"not really a video", headers={"X-Filename": "a.mov"})
    assert up.status_code == 200 and up.json()["examples"][0]["status"] == "waiting"
    assert client.post(f"/api/studio/styles/{s['id']}/examples", content=b"").status_code == 400
    bad = client.post(f"/api/studio/styles/{s['id']}/link", json={"url": "http://127.0.0.1/x"})
    assert bad.status_code == 422 and "tiktok.com" in bad.json()["detail"]
    g = client.put(f"/api/studio/styles/{s['id']}/guide", json={"text": "# Kos\n- Length: 20 s"}).json()
    assert g["status"] == "ready" and g["guide"].startswith("# Kos")
    assert client.put("/api/studio/styles/pov/guide", json={"text": "x"}).status_code == 400
    assert client.get("/api/studio/styles/nope").status_code == 404
    gone = client.delete(f"/api/studio/styles/{s['id']}/examples/ex-1").json()
    assert gone["examples"] == []


def test_schedule_save_and_reject(client):
    ok = client.put("/api/studio/schedule", json={"tz": "Asia/Jakarta", "slots": [{"days": [0, 3], "time": "09:00", "count": 3, "topic": "kos", "style": "pov"}]})
    assert ok.status_code == 200 and ok.json()["slots"][0]["days"] == [0, 3]
    assert client.put("/api/studio/schedule", json={"tz": "Nope/Zone", "slots": []}).status_code == 400
    assert client.put("/api/studio/schedule", json={"tz": "UTC", "slots": [{"days": [1], "time": "9am"}]}).status_code == 400


def test_scheduled_slot_starts_a_job_and_pushes(tmp_path):
    from datetime import datetime
    from zoneinfo import ZoneInfo
    st = Studio(tmp_path)
    st.save_schedule("UTC", [{"days": [0], "time": "09:00", "count": 2, "topic": "", "style": "pov"}])
    sent = []
    runner = StudioRunner(st, ask=None, notify=lambda t, m: sent.append(t))
    submitted = []
    runner.submit = lambda kind, key: submitted.append(key)
    mon = datetime(2026, 11, 30, 9, 0, tzinfo=ZoneInfo("UTC")).timestamp()
    assert runner.fire_due(mon) == []          # no topic and nothing made yet: skip
    st.save_schedule("UTC", [{"days": [0], "time": "09:00", "count": 2, "topic": "kos tours", "style": "pov"}])
    started = runner.fire_due(mon + 7 * 86400)
    assert len(started) == 1 and submitted == started and st.job(started[0]).data["trigger"] == "schedule"


def test_make_ask_uses_the_engine_runner(tmp_path):
    seen = {}

    async def runner(**kw):
        seen.update(kw)
        return SimpleNamespace(text="hi", structured={"videos": []}, cost_usd=0.01, is_error=False, error="")

    ans = make_ask(runner)("p", system="s", model="haiku", schema={"type": "object"})
    assert ans.data == {"videos": []} and ans.cost_usd == 0.01 and not ans.error
    assert seen["tools"] == [] and seen["model"] == "haiku" and seen["env"]["ENABLE_CLAUDEAI_MCP_SERVERS"] == "false"
    make_ask(runner)("p", system="s", model="haiku", files_dir=tmp_path)
    assert seen["tools"] == ["Read"] and seen["cwd"] == tmp_path

    async def failing(**kw):
        return SimpleNamespace(text="", structured=None, cost_usd=None, is_error=True, error="limit")
    assert make_ask(failing)("p", system="s", model="haiku").error == "limit"


def test_notifier_send(monkeypatch):
    from server.notify import Notifier
    posts = []
    n = Notifier("https://ntfy.sh", "t", "https://chacha.example", post=lambda u, b, tok: posts.append(b), background=False)
    n.send("3 videos ready", "cheap eats", "/studio")
    assert posts[0]["click"] == "https://chacha.example/studio" and posts[0]["title"] == "3 videos ready"


def test_real_mode_falls_back_to_the_engine_runner(tmp_path):
    from orchestra.runner import run_agent
    from server.app import make_studio_runner
    mgr = RunManager(tmp_path / "runs", fake_mode=False)
    mgr.runner = None
    r = make_studio_runner(mgr, tmp_path / "studio-data")
    assert r.ask.__closure__ and any(c.cell_contents is run_agent for c in r.ask.__closure__)
