"""The studio's folder: styles, jobs, posted marks, schedule and the dashboard numbers.

    <root>/styles/<slug>/  style.md, meta.json, examples/, work/
    <root>/jobs/<id>/      job.json, scripts/, audio/, videos/
    <root>/posted.json     {"<job>/<slug>": posted_at}
    <root>/schedule.json   {"tz": "...", "slots": [{"days": [0, 3], "time": "09:00", "count": 3, "topic": "", "style": ""}]}
"""

from __future__ import annotations

import json
import re
import secrets
import shutil
import time
from datetime import datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

from . import styles as stylelib
from .pipeline import Job, STYLE_MODEL, new_job_data

_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,63}")
DAY = 86400
WEEKDAYS = ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"]
VIDEO_EXT = (".mp4", ".mov", ".webm", ".mkv")


def _read(p: Path, default):
    try:
        return json.loads(p.read_text()) if p.exists() else default
    except json.JSONDecodeError:
        return default


def _write(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(p.suffix + ".tmp")
    tmp.write_text(json.dumps(data, indent=1, ensure_ascii=False))
    tmp.replace(p)


class Studio:
    def __init__(self, root: Path):
        self.root = Path(root)
        (self.root / "styles").mkdir(parents=True, exist_ok=True)
        (self.root / "jobs").mkdir(parents=True, exist_ok=True)

    # ---- styles ---------------------------------------------------------------------------------
    def style_dir(self, slug: str) -> Path:
        if not _ID.fullmatch(slug or ""):
            raise stylelib.StyleError("Unknown style")
        return self.root / "styles" / slug

    def styles(self) -> list[dict]:
        out = [{"id": k, "name": name, "builtin": True, "guide": guide, "examples": [], "status": "ready"}
               for k, (name, guide) in stylelib.BUILTIN.items()]
        for d in sorted((self.root / "styles").iterdir()):
            if (d / "meta.json").exists():
                out.append(self.style(d.name))
        return out

    def style(self, slug: str) -> dict:
        if slug in stylelib.BUILTIN:
            name, guide = stylelib.BUILTIN[slug]
            return {"id": slug, "name": name, "builtin": True, "guide": guide, "examples": [], "status": "ready"}
        d = self.style_dir(slug)
        meta = _read(d / "meta.json", None)
        if meta is None:
            raise stylelib.StyleError("Unknown style")
        guide = (d / "style.md").read_text() if (d / "style.md").exists() else ""
        return {"id": slug, "builtin": False, "guide": guide, **meta}

    def create_style(self, name: str) -> dict:
        name = " ".join((name or "").split())[:60]
        if not name:
            raise stylelib.StyleError("Give the style a name")
        slug = base = stylelib.slugify(name)
        n = 2
        while slug in stylelib.BUILTIN or (self.root / "styles" / slug).exists():
            slug, n = f"{base}-{n}", n + 1
        _write(self.style_dir(slug) / "meta.json", {"name": name, "examples": [], "status": "empty", "error": "",
                                                    "created": time.time(), "cost_usd": 0.0})
        return self.style(slug)

    def _meta(self, slug: str) -> dict:
        return _read(self.style_dir(slug) / "meta.json", {})

    def _save_meta(self, slug: str, meta: dict) -> None:
        _write(self.style_dir(slug) / "meta.json", meta)

    def add_example(self, slug: str, data: bytes | None = None, src: Path | None = None, ext: str = ".mp4") -> dict:
        """Store an uploaded file (bytes) or a downloaded one (src) as the next example."""
        meta = self._meta(slug)
        if not meta:
            raise stylelib.StyleError("Unknown style")
        if len(meta["examples"]) >= 3:
            raise stylelib.StyleError("A style learns from up to 3 examples")
        ext = ext.lower() if ext.lower() in VIDEO_EXT else ".mp4"
        ex_id = f"ex-{len(meta['examples']) + 1}"
        dest = self.style_dir(slug) / "examples" / f"{ex_id}{ext}"
        dest.parent.mkdir(parents=True, exist_ok=True)
        if src is not None:
            shutil.move(str(src), dest)
        else:
            if not data:
                raise stylelib.StyleError("The upload was empty")
            if len(data) > stylelib.MAX_EXAMPLE_BYTES:
                raise stylelib.StyleError("Keep examples under 150 MB")
            dest.write_bytes(data)
        meta["examples"].append({"id": ex_id, "file": dest.name, "facts": None, "status": "waiting", "error": ""})
        meta["status"] = "waiting"
        self._save_meta(slug, meta)
        return self.style(slug)

    def remove_example(self, slug: str, ex_id: str) -> dict:
        meta = self._meta(slug)
        keep = [e for e in meta.get("examples", []) if e["id"] != ex_id]
        for e in meta.get("examples", []):
            if e["id"] == ex_id:
                (self.style_dir(slug) / "examples" / e["file"]).unlink(missing_ok=True)
                shutil.rmtree(self.style_dir(slug) / "work" / ex_id, ignore_errors=True)
        meta["examples"] = keep
        self._save_meta(slug, meta)
        return self.style(slug)

    def save_guide(self, slug: str, text: str) -> dict:
        if slug in stylelib.BUILTIN:
            raise stylelib.StyleError("Built-in styles can't be edited; make your own")
        d = self.style_dir(slug)
        if not (d / "meta.json").exists():
            raise stylelib.StyleError("Unknown style")
        (d / "style.md").write_text((text or "").strip()[:6000] + "\n")
        meta = self._meta(slug)
        meta["status"] = "ready"
        self._save_meta(slug, meta)
        return self.style(slug)

    def learn(self, slug: str, ask, transcribe=stylelib.transcribe_local, on_change=lambda s: None) -> dict:
        """Measure each new example (free), then one Claude call writes style.md. Errors land in meta.json."""
        d = self.style_dir(slug)
        meta = self._meta(slug)
        if not meta.get("examples"):
            raise stylelib.StyleError("Add an example video first")
        meta.update(status="learning", error="")
        self._save_meta(slug, meta)
        on_change(slug)
        try:
            for e in meta["examples"]:
                if e.get("facts"):
                    continue
                e["status"] = "reading"
                self._save_meta(slug, meta)
                on_change(slug)
                try:
                    e["facts"] = stylelib.example_facts(d / "examples" / e["file"], d / "work" / e["id"], transcribe)
                    e["status"], e["error"] = "read", ""
                except (stylelib.StyleError, OSError) as err:
                    e["status"], e["error"] = "failed", str(err)[:300]
                self._save_meta(slug, meta)
            good = [e for e in meta["examples"] if e.get("facts")]
            if not good:
                raise stylelib.StyleError("None of the examples could be read")
            ans = ask(stylelib.guide_prompt(meta["name"], good), system=stylelib.GUIDE_SYSTEM, model=STYLE_MODEL, files_dir=d)
            meta["cost_usd"] = round(meta.get("cost_usd", 0) + (ans.cost_usd or 0), 4)
            if ans.error or not ans.text.strip():
                raise stylelib.StyleError(f"The style call failed ({ans.error or 'no answer'})")
            (d / "style.md").write_text(ans.text.strip() + "\n")
            meta.update(status="ready", error="")
        except Exception as err:
            meta.update(status="failed", error=str(err)[:300])
        self._save_meta(slug, meta)
        on_change(slug)
        return self.style(slug)

    # ---- jobs -----------------------------------------------------------------------------------
    def new_job(self, topic: str, count: int, style: str, trigger: str = "you", now: float | None = None) -> Job:
        topic = " ".join((topic or "").split())[:300]
        if not topic:
            raise ValueError("Type a topic first")
        st = self.style(style or "listicle")
        if not st["guide"].strip():
            raise ValueError("That style has no guide yet: add an example or write one")
        now = now or time.time()
        job_id = time.strftime("%Y%m%d-%H%M%S", time.localtime(now)) + "-" + secrets.token_hex(3)
        d = self.root / "jobs" / job_id
        d.mkdir(parents=True)
        job = Job(d, new_job_data(topic, count, st["id"], st["guide"], trigger, now))
        job.save()
        return job

    def job(self, job_id: str) -> Job:
        if not _ID.fullmatch(job_id or "") or not (self.root / "jobs" / job_id / "job.json").exists():
            raise KeyError(job_id)
        return Job.load(self.root / "jobs" / job_id)

    def jobs(self, limit: int = 50) -> list[Job]:
        ds = sorted((d for d in (self.root / "jobs").iterdir() if (d / "job.json").exists()), reverse=True)
        return [Job.load(d) for d in ds[:limit]]

    def recover(self) -> None:
        """After a restart, jobs that were running or queued can only be retried."""
        for j in self.jobs(500):
            if j.data["status"] in ("running", "queued"):
                j.data.update(status="interrupted", step="", error="The server restarted. Retry picks up where it stopped.")
                j.save()

    def recent_titles(self, n: int = 20) -> list[str]:
        return [v["title"] for j in self.jobs(10) for v in j.data["videos"]][:n]

    # ---- videos, posted, stats ---------------------------------------------------------------------
    def videos(self) -> list[dict]:
        posted = _read(self.root / "posted.json", {})
        out = []
        for j in self.jobs(200):
            for v in j.data["videos"]:
                item_id = f"{j.id}/{v['slug']}"
                mp4 = j.dir / "videos" / f"{v['slug']}.mp4"
                out.append({"id": item_id, "job_id": j.id, "name": v["slug"], "title": v["title"], "caption": v["caption"],
                            "hashtags": ["#" + t for t in v["hashtags"]], "voice": v["voice"], "seconds": v.get("seconds"),
                            "style": j.data["style"], "video": mp4.exists() and v.get("rendered", False),
                            "created": round(mp4.stat().st_mtime if mp4.exists() else j.data["created"], 2),
                            "posted_at": posted.get(item_id), "error": v.get("error", "")})
        out.sort(key=lambda i: i["created"], reverse=True)
        return out

    def set_posted(self, item_id: str, on: bool, now: float | None = None) -> dict:
        if not any(v["id"] == item_id for v in self.videos()):
            raise KeyError(item_id)
        marks = _read(self.root / "posted.json", {})
        if on:
            marks[item_id] = round(now or time.time(), 2)
        else:
            marks.pop(item_id, None)
        _write(self.root / "posted.json", marks)
        return next(v for v in self.videos() if v["id"] == item_id)

    def video_path(self, job_id: str, name: str) -> Path:
        job = self.job(job_id)
        v = next((v for v in job.data["videos"] if v["slug"] == name and v.get("rendered")), None)
        p = job.dir / "videos" / f"{name}.mp4"
        if not v or not p.exists():
            raise KeyError(name)
        return p

    def stats(self, now: float | None = None, tz: str | None = None) -> dict:
        now = now or time.time()
        zone = ZoneInfo(tz or self.schedule()["tz"])
        today = datetime.fromtimestamp(now, zone).date()
        vids = self.videos()
        week = now - 7 * DAY
        days = []
        for back in range(6, -1, -1):
            day = today - timedelta(days=back)
            n = sum(1 for v in vids if v["video"] and datetime.fromtimestamp(v["created"], zone).date() == day)
            days.append({"day": WEEKDAYS[day.weekday()], "date": day.isoformat(), "count": n})
        made = [v for v in vids if v["video"] and v["created"] >= week]
        return {"ready": sum(1 for v in vids if v["video"] and not v["posted_at"]),
                "posted_week": sum(1 for v in vids if v["posted_at"] and v["posted_at"] >= week),
                "made_week": len(made), "seconds_week": round(sum(v["seconds"] or 0 for v in made), 1), "days": days}

    # ---- schedule ---------------------------------------------------------------------------------
    def schedule(self) -> dict:
        s = _read(self.root / "schedule.json", {})
        return {"tz": s.get("tz") or "UTC", "slots": s.get("slots", []), "fired": s.get("fired", {})}

    def save_schedule(self, tz: str, slots: list[dict]) -> dict:
        try:
            ZoneInfo(tz)
        except Exception as e:
            raise ValueError(f"Unknown time zone: {tz}") from e
        clean = []
        for s in slots[:6]:
            days = sorted({int(d) for d in s.get("days", []) if 0 <= int(d) <= 6})
            if not days or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(s.get("time", ""))):
                raise ValueError("Each slot needs days and a time like 09:00")
            style = str(s.get("style") or "listicle")
            self.style(style)
            clean.append({"days": days, "time": s["time"], "count": max(1, min(int(s.get("count", 3)), 6)),
                          "topic": " ".join(str(s.get("topic", "")).split())[:300], "style": style})
        cur = self.schedule()
        _write(self.root / "schedule.json", {"tz": tz, "slots": clean, "fired": cur["fired"]})
        return self.schedule()

    def due(self, now: float | None = None) -> list[dict]:
        """Slots whose minute is now and that haven't fired this minute. Marks them fired."""
        now = now or time.time()
        s = self.schedule()
        local = datetime.fromtimestamp(now, ZoneInfo(s["tz"]))
        key = local.strftime("%Y-%m-%d %H:%M")
        out = []
        for i, slot in enumerate(s["slots"]):
            if local.weekday() in slot["days"] and local.strftime("%H:%M") == slot["time"] and s["fired"].get(str(i)) != key:
                s["fired"][str(i)] = key
                out.append(slot)
        if out:
            _write(self.root / "schedule.json", s)
        return out
