"""ask_user: the orchestrator's stop for your OK (M12). Offline."""

import asyncio

from orchestra.approvals import ApprovalBroker
from orchestra.config import Config
from orchestra.fake import FakeRunner
from orchestra.orchestrator import create_run
from orchestra.state import read_events
from orchestra.tools import TOOL_NAMES, OrchestraTools


def setup(tmp_path, interactive=True):
    s = create_run("Make a short", Config(), tmp_path)
    s.approvals = ApprovalBroker(s, interactive=interactive)
    (s.workspace / "ideas").mkdir()
    (s.workspace / "ideas" / "1.md").write_text("# Idea 1")
    return s, OrchestraTools(s, runner=FakeRunner({}))


def text(res):
    return " ".join(c["text"] for c in res["content"])


def test_ask_user_waits_and_carries_your_message(tmp_path):
    s, tools = setup(tmp_path)

    async def go():
        task = asyncio.create_task(tools.ask_user({"question": "Pick a story. I recommend #1.",
                                                   "files": ["ideas/1.md", "../etc/passwd", "missing.png"],
                                                   "recommendation": "#1"}))
        await asyncio.sleep(0.05)
        ev = [e for e in read_events(s.run_dir) if e["type"] == "approval_requested"][-1]
        assert ev["agent"] == "orchestrator" and ev["tool"] == "ask_user" and ev["question"].startswith("Pick")
        assert ev["files"] == ["ideas/1.md"] and ev["recommendation"] == "#1"
        s.steer("go with #3, darker")
        assert s.approvals.resolve(ev["approval_id"], True)
        return await task

    out = text(asyncio.run(go()))
    assert "said GO" in out and "go with #3, darker" in out
    assert [e["decision"] for e in read_events(s.run_dir) if e["type"] == "approval_resolved"] == ["approved"]


def test_ask_user_not_yet_and_timeout(tmp_path, monkeypatch):
    s, tools = setup(tmp_path)

    async def deny():
        task = asyncio.create_task(tools.ask_user({"question": "Do these characters work?"}))
        await asyncio.sleep(0.05)
        ev = [e for e in read_events(s.run_dir) if e["type"] == "approval_requested"][-1]
        s.approvals.resolve(ev["approval_id"], False)
        return await task
    assert "NOT YET" in text(asyncio.run(deny())) and "offer different options" in text(asyncio.run(deny()))

    import orchestra.tools as tools_mod
    monkeypatch.setattr(tools_mod, "ASK_TIMEOUT", 0.05)
    out = text(asyncio.run(tools.ask_user({"question": "Q?", "recommendation": "#2"})))
    assert "No answer in time" in out
    assert read_events(s.run_dir)[-1]["decision"] == "expired"


def test_ask_user_without_a_viewer_goes_ahead(tmp_path):
    s, tools = setup(tmp_path, interactive=False)
    out = text(asyncio.run(tools.ask_user({"question": "Pick", "recommendation": "#1"})))
    assert "Go ahead with your recommendation: #1" in out
    assert not [e for e in read_events(s.run_dir) if e["type"] == "approval_requested"]
    assert text(asyncio.run(tools.ask_user({}))) == "question is required"


def test_ask_user_is_an_orchestrator_tool():
    assert "ask_user" in TOOL_NAMES


def test_media_files_stream_at_any_size_and_text_stays_capped(tmp_path, monkeypatch):
    from fastapi.testclient import TestClient
    from server.app import create_app
    from server.runs import RunManager
    monkeypatch.delenv("APP_TOKEN", raising=False)
    mgr = RunManager(tmp_path / "runs", fake_mode=True, fake_delay=0.0)
    with TestClient(create_app(mgr, web_dist=tmp_path / "nodist", schedule=False)) as c:
        run_id = c.post("/api/runs", json={"task": "Research e-wallets"}).json()["id"]
        ws = mgr.workspace(run_id)
        ws.mkdir(parents=True, exist_ok=True)
        (ws / "big.mp4").write_bytes(b"\0" * (3 * 1024 * 1024))
        (ws / "big.txt").write_text("x" * (3 * 1024 * 1024))
        r = c.get(f"/api/runs/{run_id}/files/big.mp4")
        assert r.status_code == 200 and r.headers["content-type"] == "video/mp4" and len(r.content) == 3 * 1024 * 1024
        assert c.get(f"/api/runs/{run_id}/files/big.txt").status_code == 413


def test_ask_user_push_says_what_is_asked():
    from server.notify import message_for
    m = message_for({"type": "approval_requested", "tool": "ask_user", "question": "Do these characters work?"}, "Short")
    assert m["title"] == "Your OK is needed: Short" and m["message"] == "Do these characters work?"


def test_only_one_ask_user_at_a_time(tmp_path):
    """Live run 2026-12-01: the orchestrator opened the same story question twice in parallel."""
    s, tools = setup(tmp_path)

    async def go():
        first = asyncio.create_task(tools.ask_user({"question": "Pick a story"}))
        await asyncio.sleep(0.05)
        second = await tools.ask_user({"question": "Pick a story (again)"})
        ev = [e for e in read_events(s.run_dir) if e["type"] == "approval_requested"]
        s.approvals.resolve(ev[-1]["approval_id"], True)
        return second, await first, len(ev)

    second, first, asked = asyncio.run(go())
    assert second.get("is_error") and "already waiting" in text(second)
    assert "said GO" in text(first) and asked == 1


def test_ask_user_refuses_progress_and_keep_waiting_questions(tmp_path):
    s, tools = setup(tmp_path)
    for q in ["The render is still running. Reply ok to continue waiting.",
              "Should I continue?", "Progress update: 3 of 5 sets done"]:
        res = asyncio.run(tools.ask_user({"question": q}))
        assert res.get("is_error") and "Not a stop" in text(res), q
    assert not [e for e in read_events(s.run_dir) if e["type"] == "approval_requested"]


def test_ask_user_caps_stops_per_run(tmp_path):
    from orchestra.tools import MAX_ASKS
    s, tools = setup(tmp_path)

    async def one():
        task = asyncio.create_task(tools.ask_user({"question": "Do these characters work?"}))
        await asyncio.sleep(0.02)
        ev = [e for e in read_events(s.run_dir) if e["type"] == "approval_requested"][-1]
        s.approvals.resolve(ev["approval_id"], True)
        return await task

    for _ in range(MAX_ASKS):
        asyncio.run(one())
    res = asyncio.run(tools.ask_user({"question": "Pick a song"}))
    assert res.get("is_error") and "Decide yourself" in text(res)
