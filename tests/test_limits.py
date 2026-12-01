"""Plan usage limit and stuck-worker watchdog. No model calls."""

import asyncio
import json

from orchestra import limits
from orchestra.config import Budget, Config
from orchestra.fake import FakeRunner, FakeTask, fake_client_factory
from orchestra.orchestrator import classify_error, continue_task, create_run, execute_run
from orchestra.runner import AgentResult
from orchestra.state import read_events
from orchestra.fake import FakeClient
from claude_agent_sdk import AssistantMessage, TextBlock

NOTICE = "You've hit your session limit · resets 3pm (Asia/Jakarta)"
AGENT = {"name": "a", "role": "r", "system_prompt": "p", "tools": ["files.read"]}


def events(state):
    return read_events(state.run_dir)


def test_detect_reads_the_reset_time():
    assert limits.detect(NOTICE) == "3pm (Asia/Jakarta)"
    assert limits.detect("5-hour limit reached ∙ resets 9am") == "9am"
    assert limits.detect("You've reached your usage limit.") == ""
    assert limits.detect("Claude AI usage limit reached|1764583200")   # epoch form gives a clock time
    assert limits.detect("All done, wrote report.md") is None
    # a long report that talks about API rate limits is real work, not the notice
    assert limits.detect("The API has a usage limit reached at 100 req/s. " * 20) is None
    assert classify_error("Command failed: " + NOTICE)[0] == "limit"


def test_orchestrator_hitting_the_limit_fails_with_kind_limit(tmp_path):
    s = create_run("t", Config(), tmp_path)

    async def script(tools):
        await tools.create_agent(AGENT)
        yield NOTICE

    asyncio.run(execute_run(s, runner=FakeRunner({}), client_factory=fake_client_factory(script, {"state": s})))
    last = events(s)[-1]
    assert last["type"] == "run_failed" and last["kind"] == "limit" and last["resets"] == "3pm (Asia/Jakarta)"
    assert "Continue" in last["hint"] and "nudge" not in [e["type"] for e in events(s)]


def test_worker_hitting_the_limit_pauses_the_task_and_stops_the_run(tmp_path):
    s = create_run("t", Config(), tmp_path)
    runner = FakeRunner({"[w]": FakeTask(text=NOTICE)})
    replies = []

    async def script(tools):
        await tools.create_agent(AGENT)
        replies.append(await tools.assign_task({"agent": "a", "task_id": "t1", "title": "W", "task": "[w]", "done_when": "x"}))
        yield "the worker said something"

    asyncio.run(execute_run(s, runner=runner, client_factory=fake_client_factory(script, {"state": s})))
    ev = events(s)
    assert runner.calls["checker"] == 0                      # no checker spent on a limit notice
    assert "STOPPED" in replies[0]["content"][0]["text"]
    assert s.board["t1"].status == "pending" and s.board["t1"].attempts == 0
    assert ev[-1]["type"] == "run_failed" and ev[-1]["kind"] == "limit"
    assert not any(e["type"] == "task_failed" for e in ev)
    # Continue lists the paused task as unfinished
    assert "t1" in continue_task(s.run_dir) or "W" in continue_task(s.run_dir)


def test_watchdog_stops_a_silent_worker_and_retries(tmp_path):
    cfg = Config(budget=Budget(stall_minutes=0.002, max_attempts_per_task=2))  # ~0.12 s
    s = create_run("t", cfg, tmp_path)
    runner = FakeRunner({"[hang]": FakeTask(hang=30)})

    async def script(tools):
        await tools.create_agent(AGENT)
        await tools.assign_task({"agent": "a", "task_id": "t1", "title": "H", "task": "[hang]", "done_when": "x"})
        await tools.finish({"result": "r", "give_up": True})
        yield "done"

    asyncio.run(asyncio.wait_for(
        execute_run(s, runner=runner, client_factory=fake_client_factory(script, {"state": s})), 10))
    fails = [e for e in events(s) if e["type"] == "attempt_failed"]
    assert len(fails) == 2 and fails[0]["short"] == "worker stuck" and "hung" in fails[0]["reason"]
    assert s.board["t1"].status == "failed"


def test_stall_minutes_round_trips_through_options():
    assert Config.from_options({"stall_minutes": 5}).budget.stall_minutes == 5
    assert Config().to_options()["stall_minutes"] == 20


def test_open_ask_user_keeps_the_run_waiting_and_passes_the_answer_back(tmp_path):
    """A live run asked, ran sound in parallel, and its turn ended before the user answered."""
    s = create_run("t", Config(), tmp_path)
    prompts_seen = []

    class Client(FakeClient):
        async def query(self, prompt):
            prompts_seen.append(prompt)
            await super().query(prompt)

    async def script(tools):
        await tools.create_agent(AGENT)
        await tools.assign_task({"agent": "a", "task_id": "t1", "title": "W", "task": "[w]", "done_when": "x"})
        asyncio.get_running_loop().create_task(tools.ask_user({"question": "Do these characters work?"}))
        await asyncio.sleep(0.01)
        refused = await tools.finish({"result": "done"})
        assert refused.get("is_error") and "answer" in refused["content"][0]["text"]
        yield "waiting for the user"

    def answer(event):
        if event["type"] == "approval_requested":
            asyncio.get_running_loop().call_later(0.2, s.approvals.resolve, event["approval_id"], True)

    s.add_listener(answer)
    factory = lambda options: Client(options, script, {"state": s})
    asyncio.run(asyncio.wait_for(execute_run(s, runner=FakeRunner({}), client_factory=factory,
                                             interactive=True), 10))
    second = prompts_seen[1]
    assert "The user answered" in second and "GO" in second and "Do these characters work?" in second
