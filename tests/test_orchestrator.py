"""Outer loop tests with a scripted orchestrator client. No model calls."""

import asyncio
import json

from orchestra.config import Budget, Config
from orchestra.fake import (FakeRunner, FakeTask, demo_catalog, demo_runner, demo_script,
                            fake_client_factory, DEMO_TASK)
from orchestra.orchestrator import (classify_error, continue_task, create_run, execute_run,
                                    follow_up_task)
from orchestra.state import read_events


def types(state):
    return [e["type"] for e in read_events(state.run_dir)]


def go(state, script, runner, **kw):
    factory = fake_client_factory(script, {"state": state})
    return asyncio.run(execute_run(state, runner=runner, client_factory=factory, **kw))


def test_create_run_returns_immediately_with_run_started(tmp_path):
    s = create_run("do it", Config(), tmp_path)
    assert s.status == "running" and types(s) == ["run_started"]
    meta = json.loads((s.run_dir / "meta.json").read_text())
    assert meta["task"] == "do it" and meta["auth_mode"] in ("plan", "api_key")


def test_demo_scenario_end_to_end(tmp_path):
    s = create_run(DEMO_TASK, Config(), tmp_path)

    async def answer_approvals(e):
        pass

    def auto_approve(event):
        if event["type"] == "approval_requested":
            asyncio.get_event_loop().call_soon(s.approvals.resolve, event["approval_id"], True)

    s.add_listener(auto_approve)
    go(s, demo_script, demo_runner(delay=0), catalog=demo_catalog(), interactive=True)
    t = types(s)
    assert s.status == "finished"
    assert t.count("agent_created") == 4
    assert "task_replaced" in t and "approval_requested" in t and t[-1] == "finished"
    board = json.loads((s.run_dir / "board.json").read_text())["board"]
    assert board["report-1"]["status"] == "replaced" and board["report-2"]["status"] == "done"
    assert (s.workspace / "report.md").exists()
    assert (s.run_dir / "final.md").read_text().startswith("Wrote report.md")


def test_cancel_logs_run_stopped(tmp_path):
    s = create_run("slow", Config(), tmp_path)

    async def script(tools):
        await tools.create_agent({"name": "a", "role": "r", "system_prompt": "p", "tools": ["files.read"]})
        await tools.assign_task({"agent": "a", "task_id": "t1", "title": "Slow", "task": "[slow]", "done_when": "x"})
        yield "never"

    runner = FakeRunner({"[slow]": FakeTask(tools=[("Read", {})] * 50)}, delay=0.05)

    async def main():
        task = asyncio.create_task(execute_run(s, runner=runner, client_factory=fake_client_factory(script, {"state": s})))
        await asyncio.sleep(0.2)
        task.cancel()
        try:
            await task
        except asyncio.CancelledError:
            pass

    asyncio.run(main())
    assert s.status == "stopped" and types(s)[-1] == "run_stopped"
    assert (s.run_dir / "board.json").exists()


def test_crash_is_classified(tmp_path):
    s = create_run("x", Config(), tmp_path)

    class Boom:
        def __init__(self, options): pass
        async def __aenter__(self): raise RuntimeError("Claude Code: not logged in")
        async def __aexit__(self, *a): return False

    asyncio.run(execute_run(s, runner=FakeRunner({}), client_factory=Boom))
    last = read_events(s.run_dir)[-1]
    assert last["type"] == "run_failed" and last["kind"] == "auth" and "/login" in last["hint"]
    assert s.status == "failed"


def test_classify_error():
    assert classify_error("429 rate limit")[0] == "limit"
    assert classify_error("weird")[0] == "crash"


def test_no_finish_ends_as_give_up(tmp_path):
    s = create_run("x", Config(budget=Budget(max_nudges=1)), tmp_path)

    async def script(tools):
        yield "thinking"

    go(s, script, FakeRunner({}))
    assert types(s).count("nudge") == 2 and s.status == "gave_up"


def test_continue_and_follow_up_prompts(tmp_path):
    parent = create_run(DEMO_TASK, Config(), tmp_path)

    async def script(tools):
        await tools.create_agent({"name": "a", "role": "r", "system_prompt": "p", "tools": ["files.write"]})
        await tools.assign_task({"agent": "a", "task_id": "t1", "title": "Draft", "task": "[draft] write draft.md",
                                 "done_when": "draft.md exists"})
        yield "stopping"

    go(parent, script, FakeRunner({"[draft]": FakeTask(verdicts=[False], files=[("draft.md", "x")])}))
    text = continue_task(parent.run_dir)
    assert "Unfinished" in text and "Draft" in text and DEMO_TASK in text
    child = create_run(text, Config(), tmp_path, parent_id=parent.run_id, seed_from=parent.workspace)
    assert (child.workspace / "draft.md").exists() and not (child.workspace / ".agents").exists()
    assert child.parent_id == parent.run_id
    assert "translate it" in follow_up_task(parent.run_dir, "translate it")


def test_build_demo_produces_a_working_app(tmp_path):
    import subprocess
    import sys

    from orchestra.fake import DEMO_BUILD_TASK, demo_build_runner, demo_build_script

    s = create_run(DEMO_BUILD_TASK, Config(allow_bash=True), tmp_path)
    go(s, demo_build_script, demo_build_runner(delay=0), catalog=demo_catalog(), interactive=True)
    t = types(s)
    assert s.status == "finished" and t[-1] == "finished"
    board = json.loads((s.run_dir / "board.json").read_text())["board"]
    assert board["app-1"]["attempts"] == 2 and board["app-1"]["status"] == "done"
    assert board["tests-1"]["status"] == "replaced" and board["app-fix"]["status"] == "done"
    assert {"todo.py", "test_todo.py", "README.md"} <= {p.name for p in s.workspace.iterdir()}
    # the demo app is real: its own test suite passes
    r = subprocess.run([sys.executable, "-m", "pytest", "-q", "-p", "no:cacheprovider"], cwd=s.workspace,
                       capture_output=True, text=True)
    assert r.returncode == 0, r.stdout + r.stderr
    assert "11 passed" in r.stdout


def test_pick_demo_matches_the_task():
    from orchestra.fake import demo_build_script, pick_demo
    assert pick_demo("Build a Python CLI todo app with pytest tests")[1] is demo_build_script
    assert pick_demo("Research the top 5 Indonesian e-wallets")[1] is demo_script


def test_waits_for_a_worker_still_running_after_the_turn_ends(tmp_path):
    """Live bug 2026-12-01: assign_task ran past the CLI's tool time limit, the orchestrator's turn ended,
    and the engine nudged 4 times and gave up while the worker was still working."""
    from claude_agent_sdk import AssistantMessage, ResultMessage, TextBlock
    s = create_run("Analyze the video", Config(budget=Budget(max_nudges=1)), tmp_path)
    runner = FakeRunner({"[slow]": FakeTask()}, delay=0.4)
    prompts_seen = []

    class Client:
        def __init__(self, options):
            self.options, self.n = options, 0

        async def __aenter__(self):
            return self

        async def __aexit__(self, *exc):
            return False

        async def query(self, prompt):
            self.n += 1
            prompts_seen.append(prompt)

        async def receive_response(self):
            tools = s.tools
            if self.n == 1:
                await tools.create_agent({"name": "analyst", "role": "Analyzes", "system_prompt": "You analyze.",
                                          "tools": ["files.read"], "tier": "haiku", "tier_reason": "reading"})
                # the tool call "times out": the worker keeps going in the background, the turn ends
                asyncio.get_running_loop().create_task(tools.assign_task(
                    {"agent": "analyst", "task_id": "analyze-1", "title": "Analyze", "task": "[slow] analyze it",
                     "done_when": "analysis.md exists"}))
                await asyncio.sleep(0.05)
                yield AssistantMessage(content=[TextBlock(text="It timed out; the task is still running.")], model="fake")
            elif "have now ended" in prompts_seen[-1]:
                await tools.finish({"result": "analysis.md written"})
            yield ResultMessage(subtype="success", duration_ms=1, duration_api_ms=1, is_error=False,
                                num_turns=1, session_id="x", total_cost_usd=0.01 * self.n)

    asyncio.run(execute_run(s, runner=runner, client_factory=Client))
    assert s.status == "finished" and "nudge" not in types(s)
    assert "analyze-1 (done)" in prompts_seen[1]


def test_orchestrator_tool_calls_get_a_long_time_limit(tmp_path):
    from orchestra.orchestrator import TOOL_TIMEOUT_MS
    s = create_run("x", Config(budget=Budget(max_nudges=0)), tmp_path)
    seen = {}

    def factory(options):
        seen["env"] = options.env
        return fake_client_factory(lambda tools: _nothing(), {"state": s})(options)

    asyncio.run(execute_run(s, runner=FakeRunner({}), client_factory=factory))
    assert seen["env"]["MCP_TOOL_TIMEOUT"] == str(TOOL_TIMEOUT_MS) and TOOL_TIMEOUT_MS >= 3_600_000
    assert seen["env"]["ENABLE_CLAUDEAI_MCP_SERVERS"] == "false"


async def _nothing():
    if False:
        yield ""


def test_agents_get_a_big_message_buffer(tmp_path, monkeypatch):
    """Live bug 2026-12-01: a video worker crashed on a CLI message over the SDK's 1 MB default."""
    import orchestra.runner as runner_mod
    seen = {}

    async def fake_query(prompt, options):
        seen["buf"] = options.max_buffer_size
        if False:
            yield None

    monkeypatch.setattr(runner_mod, "query", fake_query)
    asyncio.run(runner_mod.run_agent(prompt="p", system_prompt="s", tools=[], model="haiku", cwd=tmp_path, max_turns=1))
    assert seen["buf"] == runner_mod.MAX_BUFFER >= 16 * 1024 * 1024

    s = create_run("x", Config(budget=Budget(max_nudges=0)), tmp_path / "r")
    opts = {}

    def factory(options):
        opts["buf"] = options.max_buffer_size
        return fake_client_factory(lambda tools: _nothing(), {"state": s})(options)

    asyncio.run(execute_run(s, runner=FakeRunner({}), client_factory=factory))
    assert opts["buf"] == runner_mod.MAX_BUFFER
