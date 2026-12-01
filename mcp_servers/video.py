"""Free voiceovers and video renders (catalog id `video`). No API key, no Shell, no Remotion.

    python mcp_servers/video.py      # stdio; the catalog starts it for agents

Tools:
  list_voices    Edge TTS voices for a language ("en", "id-ID"...)                      (read)
  voiceover      text -> audio/<name>.mp3 plus audio/<name>.srt, captions timed per word  (write)
  render_video   audio + captions + optional background -> videos/<name>.mp4, 1080x1920   (write)

Voices come from Microsoft Edge's read-aloud service through the `edge-tts` package: free, no key,
but unofficial, so it can change without notice. Renders use ffmpeg only (no Chromium), which fits
a 2 GB VPS. Paths are relative to the agent's workspace and may not leave it.
"""

from __future__ import annotations

import asyncio
import json
import os
import re
import shutil
import subprocess
from pathlib import Path

W, H = 1080, 1920
DEFAULT_VOICE = "en-US-AndrewNeural"
SUGGESTED = ["en-US-AndrewNeural", "en-US-AvaNeural", "en-US-BrianNeural", "en-US-EmmaNeural",
             "en-GB-RyanNeural", "id-ID-ArdiNeural", "id-ID-GadisNeural"]
WORDS_PER_CAPTION = 3
MAX_TEXT = 5000
_SAFE = re.compile(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}")
_IMAGE = {".png", ".jpg", ".jpeg", ".webp"}
_CLIP = {".mp4", ".mov", ".webm", ".mkv"}
_HEX = re.compile(r"#?[0-9A-Fa-f]{6}")


class VideoError(Exception):
    pass


def inside(path: str, root: Path | None = None) -> Path:
    """Resolve a workspace path; refuse anything outside the workspace."""
    root = (root or Path.cwd()).resolve()
    p = (root / path).resolve()
    if p != root and root not in p.parents:
        raise VideoError(f"{path} is outside the workspace")
    return p


# ---- captions --------------------------------------------------------------------------------

def _ts(seconds: float) -> str:
    ms = max(0, round(seconds * 1000))
    h, ms = divmod(ms, 3_600_000)
    m, ms = divmod(ms, 60_000)
    s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def srt_from_words(words: list[tuple[float, float, str]], per: int = WORDS_PER_CAPTION) -> str:
    """Group (start, end, word) into short captions, TikTok style: a few words at a time."""
    out, n = [], 0
    for i in range(0, len(words), max(1, per)):
        chunk = words[i:i + per]
        n += 1
        text = " ".join(w for _, _, w in chunk).strip()
        out.append(f"{n}\n{_ts(chunk[0][0])} --> {_ts(chunk[-1][1])}\n{text}\n")
    return "\n".join(out)


# ---- voiceover (edge-tts) -----------------------------------------------------------------------

def _edge():
    ca = os.environ.get("SSL_CERT_FILE")
    if ca and Path(ca).is_file():   # behind a proxy with its own CA; edge-tts reads certifi at import
        try:
            import certifi
            certifi.where = lambda: ca
        except ImportError:
            pass
    try:
        import edge_tts
    except ImportError as e:
        raise VideoError("edge-tts is not installed: pip install edge-tts") from e
    return edge_tts


async def _speak(text: str, voice: str, rate: str, audio: Path) -> list[tuple[float, float, str]]:
    edge_tts = _edge()
    words: list[tuple[float, float, str]] = []
    com = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary")
    with open(audio, "wb") as f:
        async for chunk in com.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":   # offsets are in 100 ns ticks
                start = chunk["offset"] / 1e7
                words.append((start, start + chunk["duration"] / 1e7, chunk["text"]))
    return words


def voiceover(text: str, name: str, voice: str = DEFAULT_VOICE, rate: str = "+0%", speak=None) -> dict:
    """Write audio/<name>.mp3 and audio/<name>.srt. `speak` is swappable for tests."""
    text = " ".join((text or "").split())
    if not text:
        raise VideoError("No text to speak")
    if len(text) > MAX_TEXT:
        raise VideoError(f"Text is {len(text)} characters; keep a voiceover under {MAX_TEXT}")
    if not _SAFE.fullmatch(name or ""):
        raise VideoError("name must be a short slug like 'coffee-hacks'")
    if not re.fullmatch(r"[+-]\d{1,2}%", rate):
        raise VideoError("rate looks like '+10%' or '-5%'")
    audio = inside(f"audio/{name}.mp3")
    audio.parent.mkdir(parents=True, exist_ok=True)
    try:
        words = asyncio.run((speak or _speak)(text, voice, rate, audio))
    except VideoError:
        raise
    except Exception as e:   # network, unknown voice, service change
        raise VideoError(f"Voiceover failed ({type(e).__name__}): {str(e)[:300]}") from e
    if not audio.exists() or audio.stat().st_size == 0:
        raise VideoError(f"No audio came back for voice {voice}. Check the name with list_voices.")
    srt = audio.with_suffix(".srt")
    srt.write_text(srt_from_words(words))
    return {"audio": f"audio/{name}.mp3", "captions": f"audio/{name}.srt", "voice": voice,
            "seconds": round(words[-1][1], 2) if words else None, "words": len(words)}


def list_voices(language: str = "en") -> list[dict]:
    edge_tts = _edge()
    voices = asyncio.run(edge_tts.list_voices())
    lang = (language or "").lower()
    return [{"name": v["ShortName"], "gender": v.get("Gender", ""), "locale": v.get("Locale", "")}
            for v in voices if v.get("Locale", "").lower().startswith(lang)][:60]


# ---- render (ffmpeg) ------------------------------------------------------------------------------

CAPTION_STYLE = ("FontName=DejaVu Sans,FontSize=16,Bold=1,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,"
                 "BorderStyle=1,Outline=3,Shadow=0,Alignment=5,MarginV=0")


def ffmpeg_args(audio: str, out: str, captions: str = "", background: str = "", color: str = "#111111",
                threads: int = 2) -> list[str]:
    """The ffmpeg command for a vertical video. Paths are workspace-relative; ffmpeg runs in the workspace."""
    fit = f"scale={W}:{H}:force_original_aspect_ratio=increase,crop={W}:{H},setsar=1"
    ext = Path(background).suffix.lower()
    if background and ext in _IMAGE:
        src = ["-loop", "1", "-i", background]
    elif background and ext in _CLIP:
        src = ["-stream_loop", "-1", "-i", background]
    elif background:
        raise VideoError(f"background must be an image ({', '.join(sorted(_IMAGE))}) or a clip ({', '.join(sorted(_CLIP))})")
    else:
        if not _HEX.fullmatch(color or ""):
            raise VideoError("color looks like '#111111'")
        src = ["-f", "lavfi", "-i", f"color=c=0x{color.lstrip('#')}:s={W}x{H}:r=30"]
    vf = fit + ",fps=30"
    if captions:
        vf += f",subtitles=filename={captions}:force_style='{CAPTION_STYLE}'"
    return ["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *src, "-i", audio,
            "-map", "0:v:0", "-map", "1:a:0", "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", "-movflags", "+faststart",
            "-threads", str(threads), out]


def render_video(audio: str, name: str, captions: str = "", background: str = "", color: str = "#111111") -> dict:
    """Render videos/<name>.mp4 (1080x1920, 30 fps) from an mp3, optional .srt and optional background."""
    if not shutil.which("ffmpeg"):
        raise VideoError("ffmpeg is not installed (Ubuntu: sudo apt install ffmpeg)")
    if not _SAFE.fullmatch(name or ""):
        raise VideoError("name must be a short slug like 'coffee-hacks'")
    root = Path.cwd().resolve()
    paths = {"audio": audio, "captions": captions, "background": background}
    for k, v in paths.items():
        if v:
            p = inside(v, root)
            if not p.is_file():
                raise VideoError(f"{k} file not found: {v}")
            rel = p.relative_to(root).as_posix()
            if not all(_SAFE.fullmatch(part) for part in rel.split("/")):
                raise VideoError(f"{k} path may only use letters, digits, '.', '-' and '_': {v}")
            paths[k] = rel
    out = inside(f"videos/{name}.mp4", root)
    out.parent.mkdir(parents=True, exist_ok=True)
    args = ffmpeg_args(paths["audio"], f"videos/{name}.mp4", paths["captions"], paths["background"], color)
    done = subprocess.run(args, cwd=root, capture_output=True, text=True, timeout=900)
    if done.returncode != 0 or not out.exists():
        raise VideoError("ffmpeg failed: " + (done.stderr or "")[-600:])
    return {"video": f"videos/{name}.mp4", "seconds": probe_seconds(out), "size": [W, H],
            "next": f"Write videos/{name}.md (# title, Caption: line, hashtags) so it shows in the studio."}


def probe_seconds(path: Path) -> float | None:
    if not shutil.which("ffprobe"):
        return None
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "json", str(path)],
                       capture_output=True, text=True, timeout=60)
    try:
        return round(float(json.loads(r.stdout)["format"]["duration"]), 2)
    except (ValueError, KeyError, json.JSONDecodeError):
        return None


def main() -> None:
    try:  # mcp 2.x renamed FastMCP to MCPServer; same decorator API
        from mcp.server.mcpserver import MCPServer as Server
    except ImportError:
        from mcp.server.fastmcp import FastMCP as Server

    app = Server("video")

    def safe(fn, *a, **kw):
        try:
            return fn(*a, **kw)
        except VideoError as e:
            return {"error": str(e)}

    @app.tool(name="list_voices")
    def list_voices_tool(language: str = "en") -> list | dict:
        """Free voices for a language prefix ("en", "en-US", "id-ID"). Good picks: en-US-AndrewNeural,
        en-US-AvaNeural, en-US-BrianNeural, en-US-EmmaNeural, en-GB-RyanNeural, id-ID-ArdiNeural, id-ID-GadisNeural."""
        return safe(list_voices, language)

    @app.tool(name="voiceover")
    def voiceover_tool(text: str, name: str, voice: str = DEFAULT_VOICE, rate: str = "+0%") -> dict:
        """Speak text into audio/<name>.mp3 and write audio/<name>.srt with captions timed to the words. Free."""
        return safe(voiceover, text, name, voice, rate)

    @app.tool(name="render_video")
    def render_video_tool(audio: str, name: str, captions: str = "", background: str = "", color: str = "#111111") -> dict:
        """Render videos/<name>.mp4 at 1080x1920: the audio, burned-in captions (.srt) and a background
        image or clip from the workspace (cropped to fill), or a plain color. Takes about real time."""
        return safe(render_video, audio, name, captions, background, color)

    app.run()


if __name__ == "__main__":
    main()
