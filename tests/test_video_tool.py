"""The free `video` tool: Edge TTS voiceovers with word-timed captions, ffmpeg renders. Offline."""

import shutil
import subprocess
import sys
from pathlib import Path

import pytest

from orchestra.catalog import load_catalog
from orchestra.config import Config

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "mcp_servers"))
import video  # noqa: E402

WORDS = [(0.1, 0.5, "Three"), (0.5, 0.9, "coffee"), (0.9, 1.4, "hacks"), (1.5, 1.8, "you"), (1.8, 2.3, "missed")]


def fake_speak(words=WORDS, audio_bytes=b"ID3fake"):
    async def speak(text, voice, rate, audio: Path):
        audio.write_bytes(audio_bytes)
        return words
    return speak


def test_captions_group_words_and_time_them():
    srt = video.srt_from_words(WORDS)
    assert srt.startswith("1\n00:00:00,100 --> 00:00:01,400\nThree coffee hacks\n")
    assert "2\n00:00:01,500 --> 00:00:02,300\nyou missed" in srt
    assert video._ts(3725.5) == "01:02:05,500"


def test_voiceover_writes_audio_and_captions(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    out = video.voiceover("  Three coffee\nhacks you missed ", "coffee-hacks", speak=fake_speak())
    assert out == {"audio": "audio/coffee-hacks.mp3", "captions": "audio/coffee-hacks.srt",
                   "voice": video.DEFAULT_VOICE, "seconds": 2.3, "words": 5}
    assert (tmp_path / "audio/coffee-hacks.srt").read_text().count("-->") == 2


@pytest.mark.parametrize("kw,msg", [
    ({"text": "", "name": "a"}, "No text"),
    ({"text": "hi", "name": "../evil"}, "slug"),
    ({"text": "hi", "name": "a", "rate": "fast"}, "rate"),
    ({"text": "x" * 6000, "name": "a"}, "under"),
])
def test_voiceover_refuses_bad_input(tmp_path, monkeypatch, kw, msg):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(video.VideoError, match=msg):
        video.voiceover(speak=fake_speak(), **kw)


def test_voiceover_reports_empty_audio_and_service_errors(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    with pytest.raises(video.VideoError, match="No audio"):
        video.voiceover("hi there", "a", speak=fake_speak([], b""))

    async def broken(*a):
        raise ConnectionError("no route")
    with pytest.raises(video.VideoError, match="ConnectionError"):
        video.voiceover("hi there", "a", speak=broken)


def test_paths_stay_in_the_workspace(tmp_path):
    assert video.inside("audio/a.mp3", tmp_path) == tmp_path.resolve() / "audio/a.mp3"
    with pytest.raises(video.VideoError, match="outside"):
        video.inside("../../etc/passwd", tmp_path)


def test_ffmpeg_args_for_color_image_and_clip():
    a = video.ffmpeg_args("audio/a.mp3", "videos/a.mp4", "audio/a.srt")
    assert a[0] == "ffmpeg" and "color=c=0x111111:s=1080x1920:r=30" in a and a[-1] == "videos/a.mp4"
    vf = a[a.index("-vf") + 1]
    assert "crop=1080:1920" in vf and "subtitles=filename=audio/a.srt" in vf and "-shortest" in a
    assert video.ffmpeg_args("a.mp3", "o.mp4", background="bg.jpg")[5:9] == ["-loop", "1", "-i", "bg.jpg"]
    assert "-stream_loop" in video.ffmpeg_args("a.mp3", "o.mp4", background="clip.mp4")
    with pytest.raises(video.VideoError, match="background"):
        video.ffmpeg_args("a.mp3", "o.mp4", background="notes.txt")
    with pytest.raises(video.VideoError, match="color"):
        video.ffmpeg_args("a.mp3", "o.mp4", color="red;rm")


def test_render_refuses_missing_and_odd_paths(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setattr(video.shutil, "which", lambda b: "/usr/bin/" + b)
    with pytest.raises(video.VideoError, match="not found"):
        video.render_video("audio/none.mp3", "a")
    (tmp_path / "my audio.mp3").write_bytes(b"x")
    with pytest.raises(video.VideoError, match="letters"):
        video.render_video("my audio.mp3", "a")
    monkeypatch.setattr(video.shutil, "which", lambda b: None)
    with pytest.raises(video.VideoError, match="ffmpeg is not installed"):
        video.render_video("audio/none.mp3", "a")


@pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")
def test_render_makes_a_vertical_mp4(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / "audio").mkdir()
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "sine=f=440:d=1.5", "audio/a.mp3"], check=True)
    (tmp_path / "audio/a.srt").write_text(video.srt_from_words(WORDS[:3]))
    out = video.render_video("audio/a.mp3", "a", "audio/a.srt", color="#1a1a2e")
    assert out["video"] == "videos/a.mp4" and (tmp_path / "videos/a.mp4").stat().st_size > 1000
    if out["seconds"] is not None:
        assert 1.0 <= out["seconds"] <= 2.0


def test_catalog_entry_needs_ffmpeg_and_edge_tts(monkeypatch):
    import orchestra.catalog as catalog
    real_which = catalog.shutil.which
    monkeypatch.setattr(catalog.shutil, "which", lambda b: None if b == "ffmpeg" else real_which(b))
    e = load_catalog().by_id["video"]
    assert e.unavailable.startswith("install ffmpeg") and "apt install ffmpeg" in e.unavailable
    monkeypatch.setattr(catalog.shutil, "which", lambda b: "/usr/bin/" + b)
    monkeypatch.setattr(catalog.importlib.util, "find_spec", lambda m: object())
    cat = load_catalog()
    assert cat.by_id["video"].unavailable is None and "video" in cat.available_ids(Config())
    ts = cat.toolset(["video"], Config())
    assert ts.mcp_servers["video"]["args"][0].endswith("mcp_servers/video.py")
    assert not ts.is_outward("mcp__video__voiceover")
