"""One studio job: scripts (one Claude call) -> voice (free) -> render (ffmpeg) -> studio cards.

A job is a folder `jobs/<id>/` with `job.json` (saved after every step) and `scripts/`, `audio/`,
`videos/`. Each video records what is done, so Retry only redoes what is missing. Renders run one at
a time: the host may have only 2 GB of RAM.

The host passes `ask`: a plain function that makes one Claude call (see `Ask`).
"""

from __future__ import annotations

import json
import re
import threading
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable, Protocol

from . import media
from .styles import slugify

SCRIPT_MODEL = "sonnet"     # one call per job writes every script
STYLE_MODEL = "haiku"       # one call per style reads the examples
MAX_VIDEOS = 6
COLORS = ["#1a1a2e", "#14213d", "#2b2d42", "#1b4332", "#3d0e1e", "#22223b"]
_HEX = re.compile(r"#[0-9a-fA-F]{6}")
_TAG = re.compile(r"#?([\w]{2,40})", re.U)
STEPS = ("scripts", "voice", "render", "cards")


@dataclass
class Answer:
    text: str = ""
    data: dict | None = None
    cost_usd: float = 0.0
    error: str = ""


class Ask(Protocol):
    def __call__(self, prompt: str, *, system: str, model: str, schema: dict | None = None,
                 files_dir: Path | None = None) -> Answer: ...


class JobStopped(Exception):
    pass


# ---- scripts --------------------------------------------------------------------------------------

SCRIPT_SCHEMA = {
    "type": "object", "required": ["videos"],
    "properties": {"videos": {"type": "array", "items": {
        "type": "object", "required": ["title", "voiceover", "caption", "hashtags", "voice"],
        "properties": {
            "title": {"type": "string"}, "hook": {"type": "string"}, "voiceover": {"type": "string"},
            "caption": {"type": "string"}, "hashtags": {"type": "array", "items": {"type": "string"}},
            "voice": {"type": "string"}, "color": {"type": "string"}}}}}}

SCRIPT_SYSTEM = """You write short vertical videos (TikTok, Reels, Shorts) that people watch to the end.
Follow the style guide exactly: length, hook timing, beats, pace, ending.
Write in the language the topic is written in, unless the guide says otherwise.
voiceover: the exact words spoken, nothing else (no stage directions, no emoji). About 2.5 words per
second of the guide's length.
For each video pick the voice that fits the script from this list (language, male or female, tone):
{voices}
caption: the post caption, one or two sentences, no hashtags. hashtags: 4 to 6, no '#'.
color: a dark background colour as #rrggbb that suits the mood.
Each video takes a different angle on the topic. Don't copy other creators' lines."""


def voices_text() -> str:
    return "\n".join(f"- {v['name']}: {v['gender']}, {v['tone']} ({v['lang']})" for v in media.VOICES)


def script_prompt(topic: str, count: int, guide: str, recent: list[str] | None = None) -> str:
    out = [f"Topic: {topic}", f"Videos: {count}", "", "Style guide:", guide.strip()]
    if recent:
        out += ["", "Already made (take new angles): " + "; ".join(recent[:20])]
    return "\n".join(out)


def clean_scripts(raw, count: int) -> list[dict]:
    items = (raw or {}).get("videos") if isinstance(raw, dict) else None
    if not isinstance(items, list) or not items:
        raise ValueError("the script call returned no videos")
    names = {v["name"] for v in media.VOICES}
    out, used = [], set()
    for i, v in enumerate(items[:count]):
        if not isinstance(v, dict) or not str(v.get("voiceover", "")).strip():
            continue
        title = " ".join(str(v.get("title") or f"Video {i + 1}").split())[:120]
        slug = slugify(title, f"video-{i + 1}")
        while slug in used:
            slug = f"{slug}-{i + 1}"
        used.add(slug)
        voice = str(v.get("voice", "")).strip()
        if voice not in names:   # not one of our free voices: use the default
            voice = media.DEFAULT_VOICE
        tags = []
        for t in v.get("hashtags") or []:
            m = _TAG.fullmatch(str(t).strip())
            if m and m.group(1).lower() not in (x.lower() for x in tags):
                tags.append(m.group(1))
        color = str(v.get("color", ""))
        out.append({"slug": slug, "title": title, "hook": str(v.get("hook", ""))[:200],
                    "voiceover": " ".join(str(v["voiceover"]).split())[:1200],
                    "caption": " ".join(str(v.get("caption", "")).split())[:600], "hashtags": tags[:8],
                    "voice": voice, "color": color if _HEX.fullmatch(color) else COLORS[i % len(COLORS)],
                    "voiced": False, "rendered": False, "seconds": None, "error": ""})
    if not out:
        raise ValueError("the script call returned no usable videos")
    return out


def card_text(v: dict) -> str:
    return f"# {v['title']}\n\nCaption: {v['caption']}\n\n{' '.join('#' + t for t in v['hashtags'])}\n\nVoice: {v['voice']}\n"


# ---- one job --------------------------------------------------------------------------------------

@dataclass
class Job:
    dir: Path
    data: dict = field(default_factory=dict)

    @property
    def id(self) -> str:
        return self.dir.name

    def save(self) -> None:
        tmp = self.dir / "job.json.tmp"
        tmp.write_text(json.dumps(self.data, indent=1, ensure_ascii=False))
        tmp.replace(self.dir / "job.json")

    @classmethod
    def load(cls, d: Path) -> "Job":
        return cls(Path(d), json.loads((Path(d) / "job.json").read_text()))


def new_job_data(topic: str, count: int, style: str, guide: str, trigger: str = "you", now: float | None = None) -> dict:
    return {"topic": topic, "count": max(1, min(int(count), MAX_VIDEOS)), "style": style, "guide": guide,
            "trigger": trigger, "status": "queued", "step": "", "created": now or time.time(), "finished": None,
            "cost_usd": 0.0, "error": "", "videos": []}


def run_job(job: Job, ask: Ask, *, recent: list[str] | None = None, stop: threading.Event | None = None,
            on_change: Callable[[Job], None] = lambda j: None, speak=None) -> Job:
    """Run (or resume) a job. Never raises for a bad step: the error lands in job.json."""
    d = job.data
    stop = stop or threading.Event()

    def mark(**kw):
        d.update(kw)
        job.save()
        on_change(job)

    def check():
        if stop.is_set():
            raise JobStopped()

    mark(status="running", error="", finished=None)
    try:
        if not d["videos"]:
            mark(step="scripts")
            ans = ask(script_prompt(d["topic"], d["count"], d["guide"], recent),
                      system=SCRIPT_SYSTEM.format(voices=voices_text()), model=SCRIPT_MODEL, schema=SCRIPT_SCHEMA)
            d["cost_usd"] = round(d.get("cost_usd", 0) + (ans.cost_usd or 0), 4)
            if ans.error:
                raise ValueError(f"the script call failed ({ans.error})")
            d["videos"] = clean_scripts(ans.data if ans.data is not None else _json_in(ans.text), d["count"])
            (job.dir / "scripts").mkdir(exist_ok=True)
            for v in d["videos"]:
                (job.dir / "scripts" / f"{v['slug']}.txt").write_text(v["voiceover"] + "\n")
            mark()
        check()
        mark(step="voice")
        for v in d["videos"]:
            if not v["voiced"]:
                check()
                try:
                    out = media.voiceover(v["voiceover"], v["slug"], v["voice"], speak=speak, root=job.dir)
                    v.update(voiced=True, error="", seconds=out.get("seconds"))
                except media.VideoError as e:
                    v["error"] = f"Voice: {e}"
                mark()
        mark(step="render")
        for v in d["videos"]:
            if v["voiced"] and not v["rendered"]:
                check()
                try:
                    out = media.render_video(f"audio/{v['slug']}.mp3", v["slug"], f"audio/{v['slug']}.srt",
                                             color=v["color"], root=job.dir)
                    v.update(rendered=True, error="", seconds=out.get("seconds") or v.get("seconds"))
                except media.VideoError as e:
                    v["error"] = f"Render: {e}"
                mark()
        mark(step="cards")
        (job.dir / "videos").mkdir(exist_ok=True)
        for v in d["videos"]:
            (job.dir / "videos" / f"{v['slug']}.md").write_text(card_text(v))
        failed = [v for v in d["videos"] if v["error"]]
        mark(status="failed" if failed else "done", step="", finished=time.time(),
             error=f"{len(failed)} of {len(d['videos'])} need a retry" if failed else "")
    except JobStopped:
        mark(status="stopped", step="", finished=time.time())
    except Exception as e:   # a bad answer or a crash: keep what's done, say why
        mark(status="failed", finished=time.time(), error=str(e)[:400])
    return job


def _json_in(text: str):
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None


# ---- offline stand-ins (tests and demo mode) ---------------------------------------------------------

def fake_ask(prompt: str, *, system: str, model: str, schema: dict | None = None, files_dir: Path | None = None) -> Answer:
    if schema is SCRIPT_SCHEMA:
        n = int(re.search(r"Videos: (\d+)", prompt).group(1))
        topic = re.search(r"Topic: (.+)", prompt).group(1)
        indo = any(w in topic.lower() for w in ("murah", "dekat", "kos", "makan"))
        voices = ["id-ID-ArdiNeural", "id-ID-GadisNeural"] if indo else ["en-US-AndrewNeural", "en-US-AvaNeural"]
        return Answer(data={"videos": [
            {"title": f"{topic.capitalize()}, part {i + 1}", "hook": f"Number {i + 1} surprised me.",
             "voiceover": f"Here is tip number {i + 1} about {topic}. It saves you time every day. Which one would you try first?",
             "caption": f"Tip {i + 1} about {topic}. Which would you try?", "hashtags": ["fyp", "tips", "students", "budget"],
             "voice": voices[i % 2], "color": COLORS[i % len(COLORS)]} for i in range(n)]}, cost_usd=0.0)
    return Answer(text="# Learned style\n- Length: 20 s.\n- Hook (first 1.2 s): price and place.\n- Beats: 3, about 6 s each.\n"
                       "- Pace: 2.4 cuts per 10 s, 3 words per caption.\n- Captions: centre, bold white.\n"
                       "- Voice: female, quick, casual.\n- Ending: a question to comment on.\n")


def fake_speak(seconds_per_word: float = 0.35):
    """A speak() that makes a silent mp3 with ffmpeg and evenly timed words: no network."""
    import subprocess

    async def speak(text, voice, rate, audio: Path):
        words = text.split()
        total = max(1.0, len(words) * seconds_per_word)
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-f", "lavfi", "-i", f"anullsrc=r=24000:cl=mono",
                        "-t", f"{total:.2f}", "-c:a", "libmp3lame", "-b:a", "32k", str(audio)], check=True)
        return [(i * seconds_per_word, (i + 1) * seconds_per_word, w) for i, w in enumerate(words)]
    return speak
