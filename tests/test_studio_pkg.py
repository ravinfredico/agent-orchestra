"""The standalone studio package (M11): scripts, jobs, styles, stats, schedule. Offline: fake ask and speech."""

import json
import shutil
import subprocess
import threading
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

import pytest

from studio import media, pipeline, styles
from studio.pipeline import Answer, Job, clean_scripts, fake_ask, fake_speak, run_job
from studio.store import Studio

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


def test_studio_never_imports_the_orchestrator():
    for f in Path(pipeline.__file__).parent.glob("*.py"):
        src = f.read_text()
        assert "orchestra" not in src.replace("orchestrator", "") and "from server" not in src, f.name


def test_clean_scripts_fixes_voices_slugs_tags_and_colors():
    raw = {"videos": [
        {"title": "Cheap eats!", "voiceover": " Eat   well ", "caption": "c", "hashtags": ["#fyp", "fyp", "bad tag", "food"], "voice": "robot", "color": "red"},
        {"title": "Cheap eats!", "voiceover": "Two", "caption": "c", "hashtags": [], "voice": "id-ID-GadisNeural", "color": "#123456"},
        {"title": "no words", "voiceover": "  ", "caption": "", "hashtags": [], "voice": ""},
    ]}
    out = clean_scripts(raw, 5)
    assert [v["slug"] for v in out] == ["cheap-eats", "cheap-eats-2"]
    assert out[0]["voice"] == media.DEFAULT_VOICE and out[1]["voice"] == "id-ID-GadisNeural"
    assert out[0]["hashtags"] == ["fyp", "food"] and out[0]["voiceover"] == "Eat well"
    assert out[0]["color"] in pipeline.COLORS and out[1]["color"] == "#123456"
    with pytest.raises(ValueError):
        clean_scripts({"videos": []}, 3)
    assert len(clean_scripts(raw, 1)) == 1


def test_script_prompt_carries_style_voices_and_recent_titles():
    p = pipeline.script_prompt("kos murah dekat UI", 3, "# POV\n- Length: 20 s", ["Old one"])
    assert "Videos: 3" in p and "# POV" in p and "Old one" in p
    assert "id-ID-ArdiNeural: male" in pipeline.SCRIPT_SYSTEM.format(voices=pipeline.voices_text())


@needs_ffmpeg
def test_a_job_makes_videos_with_cards(tmp_path):
    st = Studio(tmp_path)
    job = st.new_job("makan murah dekat kampus", 2, "pov")
    seen = []
    run_job(job, fake_ask, speak=fake_speak(0.1), on_change=lambda j: seen.append(j.data["step"]))
    d = st.job(job.id).data
    assert d["status"] == "done" and len(d["videos"]) == 2
    assert {"scripts", "voice", "render", "cards"} <= set(seen)
    v = d["videos"][0]
    assert v["voice"].startswith("id-ID") and v["voiced"] and v["rendered"]
    card = (job.dir / "videos" / f"{v['slug']}.md").read_text()
    assert card.startswith(f"# {v['title']}") and "Caption: " in card and "#fyp" in card
    items = st.videos()
    assert len(items) == 2 and items[0]["video"] and items[0]["hashtags"][0] == "#fyp"
    assert st.video_path(job.id, v["slug"]).stat().st_size > 1000


def test_voice_failure_keeps_the_rest_and_retry_redoes_only_what_is_missing(tmp_path, monkeypatch):
    st = Studio(tmp_path)
    job = st.new_job("cheap eats", 2, "listicle")
    calls = {"ask": 0, "voice": [], "render": []}

    def ask(*a, **kw):
        calls["ask"] += 1
        return fake_ask(*a, **kw)

    def voice(text, name, voice, speak=None, root=None):
        calls["voice"].append(name)
        if name.endswith("2") and len(calls["voice"]) <= 2:
            raise media.VideoError("service down")
        return {"seconds": 3.0}

    def render(audio, name, captions="", background="", color="", root=None):
        calls["render"].append(name)
        (Path(root) / "videos").mkdir(exist_ok=True)
        (Path(root) / "videos" / f"{name}.mp4").write_bytes(b"x" * 10)
        return {"seconds": 3.1}

    monkeypatch.setattr(media, "voiceover", voice)
    monkeypatch.setattr(media, "render_video", render)
    run_job(job, ask)
    d = st.job(job.id).data
    assert d["status"] == "failed" and d["error"] == "1 of 2 need a retry"
    assert [bool(v["error"]) for v in d["videos"]] == [False, True]
    run_job(st.job(job.id), ask)
    d = st.job(job.id).data
    assert d["status"] == "done" and calls["ask"] == 1 and len(calls["render"]) == 2
    assert calls["voice"][-1].endswith("2") and len(calls["voice"]) == 3


def test_a_bad_script_answer_fails_the_job_with_a_reason(tmp_path):
    st = Studio(tmp_path)
    job = st.new_job("x", 1, "story")
    run_job(job, lambda *a, **k: Answer(error="rate limited"))
    assert st.job(job.id).data["status"] == "failed" and "rate limited" in st.job(job.id).data["error"]
    job2 = st.new_job("x", 1, "story")
    run_job(job2, lambda *a, **k: Answer(text="sorry, no"))
    assert "no videos" in st.job(job2.id).data["error"]


def test_stop_ends_the_job_between_steps(tmp_path):
    st = Studio(tmp_path)
    job = st.new_job("x", 1, "story")
    stop = threading.Event()
    stop.set()
    run_job(job, fake_ask, stop=stop)
    assert st.job(job.id).data["status"] == "stopped"


def test_new_job_checks_topic_and_style_and_recover_marks_running_jobs(tmp_path):
    st = Studio(tmp_path)
    with pytest.raises(ValueError, match="topic"):
        st.new_job("  ", 3, "pov")
    with pytest.raises(styles.StyleError):
        st.new_job("x", 3, "nope")
    st.create_style("Empty one")
    with pytest.raises(ValueError, match="no guide"):
        st.new_job("x", 3, "empty-one")
    job = st.new_job("x", 99, "pov")
    assert job.data["count"] == pipeline.MAX_VIDEOS
    job.data["status"] = "running"
    job.save()
    st.recover()
    assert st.job(job.id).data["status"] == "interrupted"


def test_styles_builtin_custom_examples_and_guide(tmp_path):
    st = Studio(tmp_path)
    assert {"listicle", "pov", "myth-vs-fact", "story"} <= {s["id"] for s in st.styles()}
    s = st.create_style("Kos room tours")
    assert s["id"] == "kos-room-tours" and st.create_style("Kos room tours")["id"] == "kos-room-tours-2"
    st.add_example(s["id"], b"fake mp4")
    st.add_example(s["id"], b"fake mp4", ext=".MOV")
    s = st.add_example(s["id"], b"x")
    assert [e["file"] for e in s["examples"]] == ["ex-1.mp4", "ex-2.mov", "ex-3.mp4"]
    with pytest.raises(styles.StyleError, match="up to 3"):
        st.add_example(s["id"], b"x")
    s = st.remove_example(s["id"], "ex-2")
    assert [e["id"] for e in s["examples"]] == ["ex-1", "ex-3"]
    s = st.save_guide(s["id"], "# Mine\n- Length: 20 s")
    assert s["status"] == "ready" and s["guide"].startswith("# Mine")
    with pytest.raises(styles.StyleError):
        st.save_guide("pov", "x")
    with pytest.raises(styles.StyleError):
        st.style("../../etc")


@needs_ffmpeg
def test_learning_a_style_measures_examples_then_asks_once(tmp_path):
    st = Studio(tmp_path)
    s = st.create_style("Fast tours")
    clip = tmp_path / "clip.mp4"
    subprocess.run(["ffmpeg", "-loglevel", "error", "-f", "lavfi", "-i", "color=c=red:s=180x320:d=1.5", "-f", "lavfi",
                    "-i", "color=c=blue:s=180x320:d=1.5", "-filter_complex", "[0][1]concat=n=2:v=1", "-pix_fmt", "yuv420p",
                    str(clip)], check=True)
    st.add_example(s["id"], clip.read_bytes())
    asked = []

    def ask(prompt, **kw):
        asked.append((prompt, kw))
        return fake_ask(prompt, **kw)

    segs = [{"start": 0.4, "end": 2.6, "text": "Rp1.5 juta dekat UI, ini kamarnya"}]
    s = st.learn(s["id"], ask, transcribe=lambda p: segs)
    assert s["status"] == "ready" and s["guide"].startswith("# Learned style") and len(asked) == 1
    facts = s["examples"][0]["facts"]
    assert 2.5 <= facts["seconds"] <= 3.5 and facts["cuts"] >= 1 and len(facts["frames"]) == styles.FRAMES
    assert facts["first_words_at"] == 0.4 and facts["words_per_second"] > 0
    prompt, kw = asked[0]
    assert "work/ex-1/frame-1.jpg" in prompt and kw["files_dir"] == st.style_dir(s["id"]) and kw["model"] == "haiku"
    assert "Never copy" in kw["system"]
    # learning again doesn't re-measure
    st.learn(s["id"], ask, transcribe=lambda p: pytest.fail("measured twice"))


def test_learning_reports_unreadable_examples(tmp_path):
    st = Studio(tmp_path)
    s = st.create_style("Broken")
    st.add_example(s["id"], b"not a video")
    s = st.learn(s["id"], fake_ask, transcribe=None)
    assert s["status"] == "failed" and s["examples"][0]["status"] == "failed"


def test_fetch_link_only_takes_tiktok():
    for bad in ("file:///etc/passwd", "http://127.0.0.1:8000/x", "https://evil.com/tiktok.com/v"):
        with pytest.raises(styles.StyleError, match="tiktok.com link"):
            styles.fetch_link(bad, Path("/tmp/x.mp4"))


def _fake_job(st, created, slug, rendered=True, seconds=20.0):
    job = st.new_job("t", 1, "pov", now=created)
    job.data["videos"] = [{"slug": slug, "title": slug, "caption": "c", "hashtags": ["a"], "voice": "v", "seconds": seconds,
                           "rendered": rendered, "voiced": True, "error": ""}]
    job.data["status"] = "done"
    job.save()
    if rendered:
        (job.dir / "videos").mkdir()
        p = job.dir / "videos" / f"{slug}.mp4"
        p.write_bytes(b"x")
        import os
        os.utime(p, (created, created))
    return job


def test_stats_posted_and_week_chart(tmp_path):
    st = Studio(tmp_path)
    now = datetime(2026, 12, 1, 12, 0, tzinfo=ZoneInfo("UTC")).timestamp()
    a = _fake_job(st, now - 3600, "today")
    _fake_job(st, now - 2 * 86400, "two-days-ago", seconds=31.5)
    _fake_job(st, now - 10 * 86400, "old")
    _fake_job(st, now - 600, "script-only", rendered=False)
    st.set_posted(f"{a.id}/today", True, now=now)
    s = st.stats(now=now, tz="UTC")
    assert s["ready"] == 2 and s["posted_week"] == 1 and s["made_week"] == 2 and s["seconds_week"] == 51.5
    assert [d["count"] for d in s["days"]] == [0, 0, 0, 0, 1, 0, 1] and s["days"][-1]["day"] == "Tue"
    st.set_posted(f"{a.id}/today", False)
    assert st.stats(now=now, tz="UTC")["ready"] == 3
    with pytest.raises(KeyError):
        st.set_posted("nope/x", True)


def test_schedule_fires_once_per_minute(tmp_path):
    st = Studio(tmp_path)
    with pytest.raises(ValueError, match="time zone"):
        st.save_schedule("Mars/Base", [])
    with pytest.raises(ValueError, match="days"):
        st.save_schedule("Asia/Jakarta", [{"days": [], "time": "09:00"}])
    st.save_schedule("Asia/Jakarta", [{"days": [0, 3], "time": "09:00", "count": 9, "topic": " kos ", "style": "pov"}])
    assert st.schedule()["slots"][0]["count"] == 6
    mon_9 = datetime(2026, 11, 30, 9, 0, 20, tzinfo=ZoneInfo("Asia/Jakarta")).timestamp()
    assert [s["topic"] for s in st.due(mon_9)] == ["kos"]
    assert st.due(mon_9 + 20) == []                       # same minute: once
    assert st.due(mon_9 + 86400) == []                    # Tuesday
    assert len(st.due(mon_9 + 3 * 86400)) == 1            # Thursday
    assert json.loads((tmp_path / "schedule.json").read_text())["tz"] == "Asia/Jakarta"
