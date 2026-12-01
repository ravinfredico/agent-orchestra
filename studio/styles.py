"""Styles: how the studio's videos are shaped (length, hook, beats, pace, captions, voice, ending).

A style is a folder `styles/<slug>/` with `style.md` (the guide the script call follows), `meta.json`
and, for learned styles, `examples/*.mp4`. Learning from examples is cheap: ffmpeg finds length and
cuts and grabs 6 small frames, a local speech-to-text model (faster-whisper "tiny", optional) writes
the transcript, then one Claude call reads the facts and frames and writes `style.md`. It is done
once per style; every job after that just reads the file.

The guide copies structure and pacing, never the creator's words, audio or footage.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from urllib.parse import urlparse

BUILTIN = {
    "listicle": ("Listicle", """# Listicle
- Length: 20-30 s.
- Hook (first 1.5 s): the number and the payoff, e.g. "3 cheap eats near campus".
- Beats: 3 items, about 6 s each, each starts with its number.
- Pace: a new caption every 2-3 words; quick, no pauses.
- Voice: upbeat, matches the script's language.
- Ending: ask which one they'd pick, in a short question.
"""),
    "pov": ("POV", """# POV
- Length: 15-25 s.
- Hook (first 1.5 s): "POV:" and a situation the viewer knows.
- Beats: 3 moments that escalate; the last one is the twist or punchline.
- Pace: short sentences, present tense, second person.
- Voice: casual and close, like talking to a friend.
- Ending: one line that invites "same" comments.
"""),
    "myth-vs-fact": ("Myth vs fact", """# Myth vs fact
- Length: 20-30 s.
- Hook (first 1.5 s): state the myth as if it were true, then "wrong".
- Beats: myth, why people believe it, the fact, one proof.
- Pace: calm, clear; a pause before the fact.
- Voice: confident, explainer tone.
- Ending: "Follow for more myths about <topic>".
"""),
    "story": ("Story", """# Story
- Length: 25-40 s.
- Hook (first 2 s): the end result first ("I spent Rp0 on lunch for a week").
- Beats: setup, problem, turn, result.
- Pace: one idea per sentence; captions of 3 words.
- Voice: personal and warm.
- Ending: a question about the viewer's own experience.
"""),
}
_SLUG = re.compile(r"[^a-z0-9]+")
TIKTOK_HOSTS = {"tiktok.com", "www.tiktok.com", "m.tiktok.com", "vm.tiktok.com", "vt.tiktok.com"}
MAX_EXAMPLE_BYTES = 150 * 1024 * 1024
FRAMES = 6


class StyleError(Exception):
    pass


def slugify(text: str, fallback: str = "style") -> str:
    return _SLUG.sub("-", (text or "").lower()).strip("-")[:48] or fallback


# ---- facts from one example (free, local) ----------------------------------------------------

def _run(args: list[str], timeout: int = 300) -> subprocess.CompletedProcess:
    return subprocess.run(args, capture_output=True, text=True, timeout=timeout)


def duration(path: Path) -> float:
    r = _run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)], 60)
    try:
        return float(json.loads(r.stdout)["format"]["duration"])
    except (ValueError, KeyError, json.JSONDecodeError) as e:
        raise StyleError("That file doesn't look like a video ffmpeg can read") from e


def cut_times(path: Path, threshold: float = 0.3) -> list[float]:
    """Seconds where the picture changes a lot (scene cuts). Small frames keep memory low."""
    r = _run(["ffmpeg", "-hide_banner", "-i", str(path), "-vf", f"scale=320:-2,select='gt(scene,{threshold})',showinfo",
              "-an", "-f", "null", "-"], 600)
    return [round(float(t), 2) for t in re.findall(r"pts_time:([\d.]+)", r.stderr)]


def grab_frames(path: Path, out_dir: Path, seconds: float, n: int = FRAMES) -> list[str]:
    out_dir.mkdir(parents=True, exist_ok=True)
    names = []
    for i in range(n):
        t = seconds * (i + 0.5) / n
        name = f"frame-{i + 1}.jpg"
        _run(["ffmpeg", "-loglevel", "error", "-y", "-ss", f"{t:.2f}", "-i", str(path), "-frames:v", "1",
              "-vf", "scale=360:-2", "-q:v", "5", str(out_dir / name)], 60)
        if (out_dir / name).exists():
            names.append(name)
    return names


def transcribe_local(path: Path) -> list[dict] | None:
    """Segments [{start, end, text}] with faster-whisper tiny on the CPU, or None when it isn't installed."""
    try:
        from faster_whisper import WhisperModel
    except ImportError:
        return None
    model = WhisperModel("tiny", device="cpu", compute_type="int8")
    segments, _ = model.transcribe(str(path), vad_filter=True)
    return [{"start": round(s.start, 2), "end": round(s.end, 2), "text": s.text.strip()} for s in segments]


def example_facts(path: Path, work_dir: Path, transcribe=transcribe_local) -> dict:
    """Everything we can measure without a model."""
    if not shutil.which("ffmpeg"):
        raise StyleError("ffmpeg is not installed (Ubuntu: sudo apt install ffmpeg)")
    secs = duration(path)
    cuts = cut_times(path)
    frames = grab_frames(path, work_dir, secs)
    segs = transcribe(path) if transcribe else None
    facts = {"seconds": round(secs, 1), "cuts": len(cuts), "cuts_per_10s": round(len(cuts) / max(secs, 1) * 10, 1),
             "frames": frames, "transcript": None}
    if segs:
        text = " ".join(s["text"] for s in segs)
        words = len(text.split())
        speech = sum(s["end"] - s["start"] for s in segs) or 1
        facts.update(transcript=text[:3000], words=words, words_per_second=round(words / speech, 1),
                     first_words_at=segs[0]["start"], first_line=segs[0]["text"][:200])
    return facts


# ---- a TikTok link (best effort) -----------------------------------------------------------------

def fetch_link(url: str, dest: Path) -> Path:
    """Download a TikTok video with yt-dlp. TikTok often blocks servers: the caller offers upload instead."""
    host = (urlparse(url).hostname or "").lower()
    if urlparse(url).scheme not in ("http", "https") or host not in TIKTOK_HOSTS:
        raise StyleError("Paste a tiktok.com link, or upload the mp4")
    try:
        import yt_dlp  # noqa: F401
    except ImportError as e:
        raise StyleError("Link download isn't installed here (pip install yt-dlp). Upload the mp4 instead.") from e
    import sys
    dest.parent.mkdir(parents=True, exist_ok=True)
    r = _run([sys.executable, "-m", "yt_dlp", "--no-playlist", "--max-filesize", "150M", "-f", "mp4/best",
              "-o", str(dest), url], 180)
    if r.returncode != 0 or not dest.exists():
        raise StyleError("Couldn't get that TikTok link. TikTok often blocks servers: save the video and upload it instead.")
    return dest


# ---- the guide (one Claude call) -------------------------------------------------------------------

GUIDE_SYSTEM = """You write a style guide for short vertical videos from measured facts about example videos.
Describe structure and pacing only. Never copy the creator's words, jokes, audio or footage; describe
patterns ("price and place in the first second"), and keep any example line generic.
Output only markdown in exactly this shape, short lines:
# <style name>
- Length: ...
- Hook (first N s): ...
- Beats: ...
- Pace: ... (cuts per 10 s, words per caption)
- Captions: ...
- Voice: male or female, energy, speed, language
- Ending: ..."""


def guide_prompt(name: str, examples: list[dict]) -> str:
    lines = [f"Style name: {name}", "Examples (measured with ffmpeg and speech-to-text):"]
    for i, ex in enumerate(examples, 1):
        f = dict(ex.get("facts") or {})
        frames = f.pop("frames", [])
        lines.append(f"\nExample {i}: {json.dumps(f, ensure_ascii=False)}")
        if frames:
            lines.append(f"Frames to look at (Read them): " + ", ".join(f"work/{ex['id']}/{n}" for n in frames))
    lines.append("\nRead the frames for on-screen captions, framing and colours, then write the guide.")
    return "\n".join(lines)
