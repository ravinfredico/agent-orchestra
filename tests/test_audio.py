"""Free sound for videos (M12): narration timing, music beds, effects, the mix. Offline (fake voice)."""

import shutil
import wave

import numpy as np
import pytest

from studio import audio, media

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


def secs(path):
    with wave.open(str(path)) as w:
        return w.getnframes() / w.getframerate()


def fake_synth(sentence, voice, speed):
    return np.zeros(int(24000 * 0.1 * len(sentence.split())), dtype=np.float32) + 0.1, 24000


def test_sentences_and_word_times():
    assert audio.split_sentences("One. Two!  Three?  ") == ["One.", "Two!", "Three?"]
    w = audio.word_times([("Hi there", 0.0, 1.0)])
    assert w[0][2] == "Hi" and w[-1][1] == pytest.approx(1.0) and w[0][1] < w[1][1]


def test_narrate_times_sentences_and_writes_captions(tmp_path):
    out = audio.narrate("Sixty people danced. Nobody knows why.", "vo", "am_michael", root=tmp_path, synth=fake_synth)
    assert out["engine"] == "kokoro" and len(out["sentences"]) == 2
    s1, s2 = out["sentences"]
    assert s1["end"] == pytest.approx(0.3, abs=0.01) and s2["start"] == pytest.approx(0.58, abs=0.01)
    assert secs(tmp_path / "audio/vo.wav") == pytest.approx(out["seconds"] + audio.SR * 0 + 0.28, abs=0.05)
    assert "Sixty people danced" in (tmp_path / "audio/vo.srt").read_text()
    with pytest.raises(media.VideoError, match="slug"):
        audio.narrate("x", "../bad", root=tmp_path, synth=fake_synth)
    with pytest.raises(media.VideoError, match="speed"):
        audio.narrate("x.", "a", speed=3, root=tmp_path, synth=fake_synth)


def test_narrate_falls_back_to_edge(tmp_path, monkeypatch):
    seen = {}
    monkeypatch.setattr(audio, "kokoro_ready", lambda: False)
    monkeypatch.setattr(media, "voiceover", lambda text, name, voice, root=None: seen.update(voice=voice) or {"audio": "a.mp3"})
    out = audio.narrate("Hello there.", "vo", "bm_george", root=tmp_path)
    assert out["engine"] == "edge" and seen["voice"] == "en-GB-RyanNeural" and "Kokoro isn't set up" in out["note"]
    assert audio.narrate("Halo semua.", "vo", "id-ID-ArdiNeural", root=tmp_path)["engine"] == "edge"


def test_music_bed_and_effects(tmp_path):
    m = audio.music_bed("playful", 6, "bed", root=tmp_path)
    assert m["bpm"] == 112 and secs(tmp_path / "audio/bed.wav") == pytest.approx(6, abs=0.05)
    with pytest.raises(media.VideoError, match="mood"):
        audio.music_bed("sad-jazz", 5, "x", root=tmp_path)
    for k in audio.EFFECTS:
        r = audio.sound_effect(k, root=tmp_path)
        assert r["audio"] == f"audio/sfx-{k}.wav" and (tmp_path / r["audio"]).stat().st_size > 1000
    with pytest.raises(media.VideoError):
        audio.sound_effect("laser", root=tmp_path)


def test_mix_args_duck_music_and_place_effects():
    a = audio.mix_args("audio/vo.wav", "audio/f.m4a", "audio/bed.wav", [{"file": "audio/sfx-pop.wav", "at": 2.5, "db": -3}])
    graph = a[a.index("-filter_complex") + 1]
    assert "sidechaincompress" in graph and "volume=-14.0dB" in graph and "adelay=2500|2500" in graph
    assert "amix=inputs=3:duration=first" in graph and a[-1] == "audio/f.m4a" and "-stream_loop" in a


@needs_ffmpeg
def test_mix_audio_end_to_end(tmp_path):
    audio.narrate("One two three four. Five six seven eight.", "vo", root=tmp_path, synth=fake_synth)
    audio.music_bed("warm", 4, "bed", root=tmp_path)
    audio.sound_effect("whoosh", root=tmp_path)
    out = audio.mix_audio("audio/vo.wav", "final", "audio/bed.wav", [{"file": "audio/sfx-whoosh.wav", "at": 0.5}], root=tmp_path)
    assert out["audio"] == "audio/final.m4a" and out["seconds"] == pytest.approx(secs(tmp_path / "audio/vo.wav"), abs=0.1)
    with pytest.raises(media.VideoError, match="not found"):
        audio.mix_audio("audio/none.wav", "x", root=tmp_path)
