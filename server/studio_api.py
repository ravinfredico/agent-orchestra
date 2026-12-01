"""ChaCha's side of the studio (M11): routes, one background worker, the schedule, pushes.

The studio itself lives in the standalone `studio/` package. This file only:
  - gives it an `ask` (one Claude call through the engine's runner; a scripted one in demo mode),
  - runs its jobs and style learning one at a time on a worker thread (a 2 GB server can't render two),
  - starts scheduled jobs, and sends an ntfy push when videos are ready.
Data lives in `studio-data/` next to `runs/`.
"""

from __future__ import annotations

import asyncio
import tempfile
import threading
import time
from pathlib import Path

from fastapi import Body, FastAPI, HTTPException, Request
from fastapi.responses import FileResponse

from orchestra.connectors import DISABLE_ENV
from studio import pipeline, styles
from studio.pipeline import Answer
from studio.store import Studio

MAX_UPLOAD = styles.MAX_EXAMPLE_BYTES


def make_ask(runner):
    """A sync `ask` for the studio, backed by the engine's runner (run_agent or a test fake)."""
    def ask(prompt: str, *, system: str, model: str, schema: dict | None = None, files_dir: Path | None = None) -> Answer:
        async def go(cwd: Path):
            return await runner(prompt=prompt, system_prompt=system, tools=["Read"] if files_dir else [], model=model,
                                cwd=cwd, max_turns=8 if files_dir else 3, output_schema=schema, env=DISABLE_ENV)
        if files_dir:
            res = asyncio.run(go(Path(files_dir)))
        else:
            with tempfile.TemporaryDirectory() as tmp:
                res = asyncio.run(go(Path(tmp)))
        return Answer(text=res.text or "", data=res.structured if isinstance(res.structured, dict) else None,
                      cost_usd=res.cost_usd or 0.0, error=(res.error or "no answer") if res.is_error else "")
    return ask


def job_out(job) -> dict:
    d = job.data
    vids = d["videos"]
    return {"id": job.id, "topic": d["topic"], "count": d["count"], "style": d["style"], "status": d["status"],
            "step": d["step"], "created": d["created"], "finished": d["finished"], "cost_usd": d["cost_usd"],
            "error": d["error"], "trigger": d["trigger"],
            "progress": {"scripts": len(vids), "voiced": sum(v["voiced"] for v in vids),
                         "rendered": sum(v["rendered"] for v in vids), "total": len(vids) or d["count"]}}


def style_out(s: dict, full: bool = False) -> dict:
    out = {k: s.get(k) for k in ("id", "name", "builtin", "status", "error", "cost_usd")}
    out["examples"] = [{k: e.get(k) for k in ("id", "status", "error")} | {"seconds": (e.get("facts") or {}).get("seconds")}
                       for e in s.get("examples", [])]
    if full:
        out["guide"] = s.get("guide", "")
    return out


class StudioRunner:
    """One worker: jobs and style learning run one after another, never two at once."""

    def __init__(self, studio: Studio, ask, speak=None, notify=None):
        self.studio, self.ask, self.speak, self.notify = studio, ask, speak, notify
        self.queue: asyncio.Queue | None = None
        self.stops: dict[str, threading.Event] = {}
        self.current: str | None = None

    async def start(self):
        self.studio.recover()
        self.queue = asyncio.Queue()
        return [asyncio.create_task(self.worker()), asyncio.create_task(self.schedule_loop())]

    def submit(self, kind: str, key: str) -> None:
        if kind == "job":
            self.stops[key] = threading.Event()
        self.queue.put_nowait((kind, key))

    def stop(self, job_id: str) -> None:
        if job_id in self.stops:
            self.stops[job_id].set()

    async def worker(self):
        while True:
            kind, key = await self.queue.get()
            self.current = key
            try:
                if kind == "job":
                    await asyncio.to_thread(self.run_job, key)
                else:
                    await asyncio.to_thread(self.studio.learn, key, self.ask)
            except Exception as e:   # never let one item kill the worker
                print(f"studio: {kind} {key} crashed: {e}", flush=True)
            finally:
                self.current = None
                self.stops.pop(key, None)

    def run_job(self, job_id: str):
        job = self.studio.job(job_id)
        stop = self.stops.get(job_id) or threading.Event()
        if stop.is_set():   # stopped while waiting in the queue
            job.data.update(status="stopped", finished=time.time())
            job.save()
            return
        pipeline.run_job(job, self.ask, recent=self.studio.recent_titles(), stop=stop, speak=self.speak)
        if self.notify and job.data["status"] in ("done", "failed"):
            ready = sum(v["rendered"] for v in job.data["videos"])
            self.notify(f"{ready} video{'s' if ready != 1 else ''} ready" if job.data["status"] == "done"
                        else "Studio job needs a retry", job.data["topic"])

    async def schedule_loop(self, every: float = 20):
        while True:
            try:
                self.fire_due()
            except Exception as e:
                print(f"studio: schedule check failed: {e}", flush=True)
            await asyncio.sleep(every)

    def fire_due(self, now: float | None = None) -> list[str]:
        started = []
        for slot in self.studio.due(now):
            topic = slot["topic"] or ("new angles on: " + "; ".join(self.studio.recent_titles(5))
                                      if self.studio.recent_titles(1) else "")
            if not topic:
                continue
            job = self.studio.new_job(topic, slot["count"], slot["style"], trigger="schedule", now=now)
            self.submit("job", job.id)
            started.append(job.id)
        return started


def mount(app: FastAPI, guard, runner: StudioRunner) -> None:
    st = runner.studio

    def bad(e: Exception, code: int = 400):
        raise HTTPException(code, str(e))

    @app.get("/api/studio", dependencies=guard)
    async def studio_home():
        s = st.schedule()
        return {"stats": st.stats(), "jobs": [job_out(j) for j in st.jobs(10)], "videos": st.videos(),
                "styles": [style_out(x) for x in st.styles()], "schedule": {"tz": s["tz"], "slots": s["slots"]},
                "busy": runner.current}

    @app.post("/api/studio/jobs", dependencies=guard, status_code=201)
    async def make_videos(body: dict = Body(...)):
        try:
            job = st.new_job(str(body.get("topic", "")), int(body.get("count", 3)), str(body.get("style") or "listicle"))
        except (ValueError, styles.StyleError) as e:
            bad(e)
        runner.submit("job", job.id)
        return job_out(job)

    def get_job(job_id: str):
        try:
            return st.job(job_id)
        except KeyError:
            raise HTTPException(404, "No such job")

    @app.post("/api/studio/jobs/{job_id}/stop", dependencies=guard)
    async def stop_job(job_id: str):
        job = get_job(job_id)
        runner.stop(job_id)
        return job_out(job)

    @app.post("/api/studio/jobs/{job_id}/retry", dependencies=guard)
    async def retry_job(job_id: str):
        job = get_job(job_id)
        if job.data["status"] not in ("failed", "stopped", "interrupted"):
            raise HTTPException(409, "Only a failed, stopped or interrupted job can be retried")
        job.data.update(status="queued", error="")
        job.save()
        runner.submit("job", job_id)
        return job_out(job)

    @app.post("/api/studio/videos/{job_id}/{name}/posted", dependencies=guard)
    async def posted(job_id: str, name: str, body: dict = Body(...)):
        try:
            return st.set_posted(f"{job_id}/{name}", bool(body.get("posted", True)))
        except KeyError:
            raise HTTPException(404, "No such video")

    @app.get("/api/studio/videos/{job_id}/{name}.mp4", dependencies=guard)
    async def video_file(job_id: str, name: str):
        try:
            return FileResponse(st.video_path(job_id, name), media_type="video/mp4")
        except KeyError:
            raise HTTPException(404, "No such video")

    # ---- styles -----------------------------------------------------------------------------
    def get_style(style_id: str) -> dict:
        try:
            return st.style(style_id)
        except styles.StyleError:
            raise HTTPException(404, "No such style")

    @app.get("/api/studio/styles/{style_id}", dependencies=guard)
    async def style(style_id: str):
        return style_out(get_style(style_id), full=True)

    @app.post("/api/studio/styles", dependencies=guard, status_code=201)
    async def new_style(body: dict = Body(...)):
        try:
            return style_out(st.create_style(str(body.get("name", ""))), full=True)
        except styles.StyleError as e:
            bad(e)

    @app.post("/api/studio/styles/{style_id}/examples", dependencies=guard)
    async def upload_example(style_id: str, request: Request):
        """The raw video file is the request body (no multipart). X-Filename gives its extension."""
        get_style(style_id)
        name = request.headers.get("x-filename", "example.mp4")
        tmp = Path(tempfile.mkstemp(suffix=Path(name).suffix or ".mp4")[1])
        size = 0
        try:
            with tmp.open("wb") as f:
                async for chunk in request.stream():
                    size += len(chunk)
                    if size > MAX_UPLOAD:
                        raise HTTPException(413, "Keep examples under 150 MB")
                    f.write(chunk)
            if size == 0:
                raise HTTPException(400, "The upload was empty")
            return style_out(st.add_example(style_id, src=tmp, ext=Path(name).suffix or ".mp4"), full=True)
        except styles.StyleError as e:
            bad(e)
        finally:
            tmp.unlink(missing_ok=True)

    @app.post("/api/studio/styles/{style_id}/link", dependencies=guard)
    async def example_from_link(style_id: str, body: dict = Body(...)):
        get_style(style_id)
        tmp = Path(tempfile.mkdtemp()) / "link.mp4"
        try:
            await asyncio.to_thread(styles.fetch_link, str(body.get("url", "")).strip(), tmp)
            return style_out(st.add_example(style_id, src=tmp), full=True)
        except styles.StyleError as e:
            bad(e, 422)

    @app.delete("/api/studio/styles/{style_id}/examples/{ex_id}", dependencies=guard)
    async def remove_example(style_id: str, ex_id: str):
        get_style(style_id)
        return style_out(st.remove_example(style_id, ex_id), full=True)

    @app.post("/api/studio/styles/{style_id}/learn", dependencies=guard)
    async def learn(style_id: str):
        s = get_style(style_id)
        if s["builtin"] or not s.get("examples"):
            raise HTTPException(400, "Add an example video first")
        runner.submit("learn", style_id)
        return style_out(s, full=True) | {"status": "queued"}

    @app.put("/api/studio/styles/{style_id}/guide", dependencies=guard)
    async def save_guide(style_id: str, body: dict = Body(...)):
        get_style(style_id)
        try:
            return style_out(st.save_guide(style_id, str(body.get("text", ""))), full=True)
        except styles.StyleError as e:
            bad(e)

    @app.put("/api/studio/schedule", dependencies=guard)
    async def save_schedule(body: dict = Body(...)):
        try:
            s = st.save_schedule(str(body.get("tz") or "UTC"), list(body.get("slots") or []))
        except (ValueError, TypeError, styles.StyleError) as e:
            bad(e)
        return {"tz": s["tz"], "slots": s["slots"]}
