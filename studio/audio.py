"""Sound for videos, all free and offline (M12): a natural narrator, a music bed, sound effects, a mix.

  narrate      Kokoro (open-source voice model, CPU) -> wav + mp3 + word-timed .srt + sentence times.
               Falls back to Edge voices (media.voiceover) when the model isn't downloaded or for Indonesian.
  music_bed    a mood-based music bed composed in code (no library, no network)
  sound_effect whoosh, pop, boom, ding, tick, riser, crowd, drumroll, made in code
  mix_audio    voice + music (lowered under the voice) + effects at given seconds -> one track

Kokoro files: KOKORO_DIR (default ~/.cache/chacha/kokoro) with kokoro-v1.0.int8.onnx and voices-v1.0.bin
from https://github.com/thewh1teagle/kokoro-onnx/releases (deploy/setup-ubuntu.sh downloads them).
"""

from __future__ import annotations

import math
import os
import re
import shutil
import subprocess
import wave
from pathlib import Path

from . import media

SR = 44100
KOKORO_FILES = ("kokoro-v1.0.int8.onnx", "voices-v1.0.bin")
KOKORO_VOICES = {
    "am_michael": "male, warm storyteller", "am_adam": "male, deep", "am_fenrir": "male, energetic",
    "bm_george": "male, British, documentary", "bm_lewis": "male, British, calm",
    "af_heart": "female, warm", "af_bella": "female, bright", "af_nicole": "female, soft, close",
    "bf_emma": "female, British, clear", "bf_isabella": "female, British, lively",
}
MOODS = ("mysterious", "playful", "epic", "tense", "warm")
EFFECTS = ("whoosh", "pop", "boom", "ding", "tick", "riser", "crowd", "drumroll")
_SENT = re.compile(r"(?<=[.!?…])\s+")


def kokoro_dir() -> Path:
    return Path(os.environ.get("KOKORO_DIR") or Path.home() / ".cache" / "chacha" / "kokoro")


def kokoro_ready() -> bool:
    d = kokoro_dir()
    if not all((d / f).is_file() for f in KOKORO_FILES):
        return False
    try:
        import kokoro_onnx  # noqa: F401
    except ImportError:
        return False
    return True


def _np():
    import numpy as np
    return np


def write_wav(path: Path, samples, sr: int = SR) -> None:
    np = _np()
    x = np.clip(np.asarray(samples, dtype=np.float32), -1, 1)
    if x.ndim == 1:
        x = np.stack([x, x], axis=1)
    path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(path), "wb") as w:
        w.setnchannels(2)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((x * 32767).astype("<i2").tobytes())


# ---- narration ----------------------------------------------------------------------------------

def split_sentences(text: str) -> list[str]:
    return [s.strip() for s in _SENT.split(" ".join((text or "").split())) if s.strip()]


def word_times(sentences: list[tuple[str, float, float]]) -> list[tuple[float, float, str]]:
    """Spread each sentence's words over its time by letter count (Kokoro gives no word timings)."""
    out = []
    for text, start, end in sentences:
        words = text.split()
        total = sum(len(w) + 1 for w in words) or 1
        t = start
        for w in words:
            d = (end - start) * (len(w) + 1) / total
            out.append((round(t, 3), round(t + d, 3), w))
            t += d
    return out


def _kokoro_synth():
    from kokoro_onnx import Kokoro
    d = kokoro_dir()
    k = Kokoro(str(d / KOKORO_FILES[0]), str(d / KOKORO_FILES[1]))

    def synth(sentence: str, voice: str, speed: float):
        samples, sr = k.create(sentence, voice=voice, speed=speed, lang="en-gb" if voice.startswith("b") else "en-us")
        return samples, sr
    return synth


def narrate(text: str, name: str, voice: str = "am_michael", speed: float = 1.0, pause: float = 0.28,
            root: Path | None = None, synth=None) -> dict:
    """audio/<name>.wav + .mp3 + .srt (+ sentence times). `synth(sentence, voice, speed) -> (samples, sr)` for tests."""
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]{0,80}", name or ""):
        raise media.VideoError("name must be a short slug like 'dancing-plague'")
    sentences = split_sentences(text)
    if not sentences:
        raise media.VideoError("No text to speak")
    if sum(len(s) for s in sentences) > media.MAX_TEXT:
        raise media.VideoError(f"Keep a narration under {media.MAX_TEXT} characters")
    if voice not in KOKORO_VOICES:   # an Edge voice name (e.g. Indonesian): use Edge
        out = media.voiceover(" ".join(sentences), name, voice, root=root)
        return {**out, "engine": "edge", "sentences": []}
    if synth is None:
        if not kokoro_ready():
            fallback = media.DEFAULT_VOICE if voice.startswith("a") else "en-GB-RyanNeural"
            out = media.voiceover(" ".join(sentences), name, fallback, root=root)
            return {**out, "engine": "edge", "sentences": [],
                    "note": f"Kokoro isn't set up here ({kokoro_dir()}), so this used the Edge voice {fallback}."}
        synth = _kokoro_synth()
    if not 0.5 <= speed <= 1.6:
        raise media.VideoError("speed is between 0.5 and 1.6")
    np = _np()
    chunks, spans, t = [], [], 0.0
    for s in sentences:
        samples, sr = synth(s, voice, speed)
        samples = np.asarray(samples, dtype=np.float32)
        if sr != SR:   # resample to 44.1 kHz by interpolation (fine for speech)
            idx = np.linspace(0, len(samples) - 1, int(len(samples) * SR / sr))
            samples = np.interp(idx, np.arange(len(samples)), samples).astype(np.float32)
        dur = len(samples) / SR
        spans.append((s, round(t, 3), round(t + dur, 3)))
        chunks += [samples, np.zeros(int(pause * SR), dtype=np.float32)]
        t += dur + pause
    voice_track = np.concatenate(chunks)
    peak = float(np.max(np.abs(voice_track))) or 1.0
    voice_track = voice_track / peak * 0.89
    base = media.inside(f"audio/{name}", root)
    wav = base.with_suffix(".wav")
    write_wav(wav, voice_track)
    words = word_times(spans)
    base.with_suffix(".srt").write_text(media.srt_from_words(words))
    if shutil.which("ffmpeg"):
        subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(wav), "-b:a", "160k", str(base.with_suffix(".mp3"))],
                       check=False, timeout=300)
    return {"audio": f"audio/{name}.wav", "mp3": f"audio/{name}.mp3", "captions": f"audio/{name}.srt", "engine": "kokoro",
            "voice": voice, "seconds": round(t - pause, 2), "words": len(words),
            "sentences": [{"text": s, "start": a, "end": b} for s, a, b in spans]}


# ---- music bed (composed in code) -----------------------------------------------------------------

NOTE = {n: i for i, n in enumerate(["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"])}
PLANS = {   # chords (root, minor?), bpm, drums, pluck pattern
    "mysterious": dict(chords=[("A", 1), ("F", 0), ("D", 1), ("E", 0)], bpm=78, drums="soft", arp=True, bright=0.35),
    "playful": dict(chords=[("C", 0), ("A", 1), ("F", 0), ("G", 0)], bpm=112, drums="light", arp=True, bright=0.8),
    "epic": dict(chords=[("D", 1), ("A#", 0), ("F", 0), ("C", 0)], bpm=92, drums="big", arp=False, bright=0.55),
    "tense": dict(chords=[("E", 1), ("E", 1), ("F", 0), ("E", 1)], bpm=100, drums="pulse", arp=True, bright=0.45),
    "warm": dict(chords=[("G", 0), ("D", 0), ("E", 1), ("C", 0)], bpm=86, drums="soft", arp=True, bright=0.6),
}


def _freq(name: str, octave: int) -> float:
    return 440.0 * 2 ** ((NOTE[name] + 12 * (octave - 4) - 9) / 12)


def music_bed(mood: str, seconds: float, name: str, root: Path | None = None, seed: int = 7) -> dict:
    """audio/<name>.wav: a loop-friendly music bed for the mood, `seconds` long (3 to 180)."""
    if mood not in PLANS:
        raise media.VideoError(f"mood is one of {', '.join(MOODS)}")
    seconds = max(3.0, min(float(seconds), 180.0))
    np = _np()
    rng = np.random.default_rng(seed)
    p = PLANS[mood]
    beat = 60.0 / p["bpm"]
    bar = beat * 4
    n = int(seconds * SR)
    t = np.arange(n) / SR
    out = np.zeros(n, dtype=np.float32)
    for k in range(int(math.ceil(seconds / bar))):
        root_name, minor = p["chords"][k % len(p["chords"])]
        start, end = int(k * bar * SR), min(n, int((k + 1) * bar * SR))
        if start >= n:
            break
        seg = t[start:end] - k * bar
        third = 3 if minor else 4
        notes = [_freq(root_name, 3), _freq(root_name, 4) * 2 ** (third / 12), _freq(root_name, 4) * 2 ** (7 / 12)]
        env = np.minimum(1, seg / 0.4) * np.minimum(1, (bar - seg) / 0.3)
        pad = sum(np.sin(2 * np.pi * f * seg) + 0.3 * np.sin(2 * np.pi * f * 1.003 * seg) + 0.15 * np.sin(4 * np.pi * f * seg)
                  for f in notes)
        out[start:end] += (0.07 * env * pad).astype(np.float32)
        out[start:end] += (0.10 * env * np.sin(2 * np.pi * _freq(root_name, 2) * seg)).astype(np.float32)   # bass
        if p["arp"]:
            step = beat / 2
            for j in range(8):
                s0 = start + int(j * step * SR)
                if s0 >= end:
                    break
                f = notes[[0, 1, 2, 1, 2, 0, 1, 2][j]] * 2
                L = min(int(step * 1.6 * SR), n - s0)
                tt = np.arange(L) / SR
                out[s0:s0 + L] += (0.06 * p["bright"] * np.exp(-tt * 6) * np.sin(2 * np.pi * f * tt)).astype(np.float32)
        # drums
        for b in range(4):
            s0 = start + int(b * beat * SR)
            if s0 >= n:
                break
            if p["drums"] in ("light", "big", "pulse") or (p["drums"] == "soft" and b in (0, 2)):
                L = min(int(0.35 * SR), n - s0)
                tt = np.arange(L) / SR
                kick = np.sin(2 * np.pi * (50 + 90 * np.exp(-tt * 30)) * tt) * np.exp(-tt * 9)
                out[s0:s0 + L] += ((0.22 if p["drums"] == "big" else 0.13) * kick).astype(np.float32)
            if p["drums"] in ("light", "big") and b in (1, 3):
                L = min(int(0.2 * SR), n - s0)
                tt = np.arange(L) / SR
                out[s0:s0 + L] += (0.05 * rng.standard_normal(L) * np.exp(-tt * 18)).astype(np.float32)
            if p["drums"] in ("light", "pulse"):
                for half in (0, 0.5):
                    s1 = s0 + int(half * beat * SR)
                    L = min(int(0.05 * SR), n - s1)
                    if L > 0:
                        out[s1:s1 + L] += (0.018 * rng.standard_normal(L) * np.exp(-np.arange(L) / SR * 60)).astype(np.float32)
    fade = int(min(1.5, seconds / 4) * SR)
    out[:fade] *= np.linspace(0, 1, fade)
    out[-fade:] *= np.linspace(1, 0, fade)
    out = out / (float(np.max(np.abs(out))) or 1) * 0.6
    path = media.inside(f"audio/{name}.wav", root)
    write_wav(path, out)
    return {"audio": f"audio/{name}.wav", "mood": mood, "bpm": p["bpm"], "seconds": round(seconds, 2),
            "credit": "Music composed by ChaCha (no licence needed)."}


# ---- sound effects -------------------------------------------------------------------------------

def sound_effect(kind: str, name: str = "", root: Path | None = None, seed: int = 3) -> dict:
    """audio/sfx-<kind>.wav (or <name>.wav)."""
    if kind not in EFFECTS:
        raise media.VideoError(f"kind is one of {', '.join(EFFECTS)}")
    np = _np()
    rng = np.random.default_rng(seed)
    dur = {"whoosh": 0.7, "pop": 0.18, "boom": 1.4, "ding": 1.6, "tick": 0.06, "riser": 2.0, "crowd": 2.5, "drumroll": 1.8}[kind]
    n = int(dur * SR)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n).astype(np.float32)
    if kind == "whoosh":
        env = np.sin(np.pi * t / dur) ** 2
        x = np.convolve(noise, np.ones(30) / 30, mode="same") * env * 2.5
    elif kind == "pop":
        x = np.sin(2 * np.pi * (900 - 2500 * t) * t) * np.exp(-t * 28)
    elif kind == "boom":
        x = np.sin(2 * np.pi * (45 + 60 * np.exp(-t * 6)) * t) * np.exp(-t * 2.5) + 0.25 * np.convolve(noise, np.ones(80) / 80, "same") * np.exp(-t * 4)
    elif kind == "ding":
        x = sum(a * np.sin(2 * np.pi * f * t) * np.exp(-t * d) for f, a, d in ((1320, 0.6, 2.2), (2640, 0.25, 3.5), (3960, 0.12, 5)))
    elif kind == "tick":
        x = noise * np.exp(-t * 300)
    elif kind == "riser":
        x = np.convolve(noise, np.ones(12) / 12, "same") * (t / dur) ** 2 + 0.3 * np.sin(2 * np.pi * (200 + 600 * t / dur) * t) * (t / dur)
    elif kind == "crowd":
        x = sum(np.convolve(rng.standard_normal(n), np.ones(k) / k, "same") for k in (40, 70, 110)) * (0.6 + 0.4 * np.sin(2 * np.pi * 1.3 * t))
        x *= np.minimum(1, t / 0.3) * np.minimum(1, (dur - t) / 0.4)
    else:   # drumroll
        x = np.zeros(n)
        for i, s0 in enumerate(range(0, n - 2000, int(SR * 0.045))):
            L = 1800
            x[s0:s0 + L] += noise[s0:s0 + L] * np.exp(-np.arange(L) / SR * 50) * (0.4 + 0.6 * s0 / n)
    x = x / (float(np.max(np.abs(x))) or 1) * 0.8
    path = media.inside(f"audio/{name or 'sfx-' + kind}.wav", root)
    write_wav(path, x)
    return {"audio": path.relative_to(Path(root or Path.cwd()).resolve()).as_posix(), "kind": kind, "seconds": dur}


# ---- mix -------------------------------------------------------------------------------------------

def mix_args(voice: str, out: str, music: str = "", effects: list[dict] | None = None, music_db: float = -14.0) -> list[str]:
    """ffmpeg: music lowered and ducked under the voice, effects placed at their second, all mixed."""
    inputs, filters, labels = ["-i", voice], ["[0:a]aresample=44100,aformat=channel_layouts=stereo[v]"], ["[v]"]
    i = 1
    if music:
        inputs += ["-stream_loop", "-1", "-i", music]
        filters += [f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,volume={music_db}dB[m]",
                    "[v]asplit=2[vk][vm]", "[m][vk]sidechaincompress=threshold=0.04:ratio=6:attack=20:release=400[duck]"]
        labels = ["[vm]", "[duck]"]
        i += 1
    for k, fx in enumerate(effects or []):
        ms = max(0, int(float(fx.get("at", 0)) * 1000))
        gain = float(fx.get("db", -6))
        inputs += ["-i", fx["file"]]
        filters.append(f"[{i}:a]aresample=44100,aformat=channel_layouts=stereo,volume={gain}dB,adelay={ms}|{ms}[e{k}]")
        labels.append(f"[e{k}]")
        i += 1
    filters.append(f"{''.join(labels)}amix=inputs={len(labels)}:duration=first:normalize=0,alimiter=limit=0.95[out]")
    return ["ffmpeg", "-loglevel", "error", "-y", *inputs, "-filter_complex", ";".join(filters), "-map", "[out]",
            "-c:a", "aac", "-b:a", "192k", out]


def mix_audio(voice: str, name: str, music: str = "", effects: list[dict] | None = None, music_db: float = -14.0,
              root: Path | None = None) -> dict:
    """audio/<name>.m4a: the voice on top, music under it, effects at their times. Paths are workspace-relative."""
    if not shutil.which("ffmpeg"):
        raise media.VideoError("ffmpeg is not installed (Ubuntu: sudo apt install ffmpeg)")
    root_p = Path(root or Path.cwd()).resolve()
    for p in [voice, music] + [fx.get("file", "") for fx in effects or []]:
        if p and not media.inside(p, root_p).is_file():
            raise media.VideoError(f"file not found: {p}")
    if not -40 <= music_db <= 0:
        raise media.VideoError("music_db is between -40 and 0")
    out = media.inside(f"audio/{name}.m4a", root_p)
    out.parent.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(mix_args(voice, f"audio/{name}.m4a", music, effects, music_db), cwd=root_p,
                       capture_output=True, text=True, timeout=600)
    if r.returncode != 0 or not out.exists():
        raise media.VideoError("ffmpeg mix failed: " + r.stderr[-500:])
    return {"audio": f"audio/{name}.m4a", "seconds": media.probe_seconds(out), "effects": len(effects or [])}
