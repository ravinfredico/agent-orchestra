"""MCP server for the free video tools (catalog id `video`). The work is in studio/media.py and studio/audio.py.

    python mcp_servers/video.py      # stdio; the catalog starts it for agents, in the agent's workspace
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from studio import audio  # noqa: E402
from studio.media import (DEFAULT_VOICE, VideoError, list_voices, render_video, voiceover)  # noqa: E402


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

    @app.tool(name="narrate")
    def narrate_tool(text: str, name: str, voice: str = "am_michael", speed: float = 1.0) -> dict:
        """Natural narration with Kokoro (free, offline): audio/<name>.wav + .mp3 + word-timed .srt, plus the start and
        end second of every sentence (use them to time shots). Voices: am_michael (warm storyteller), am_adam (deep),
        am_fenrir (energetic), bm_george (British documentary), bm_lewis, af_heart (warm), af_bella (bright),
        af_nicole (soft), bf_emma, bf_isabella. An Edge voice name (e.g. id-ID-ArdiNeural) uses Edge instead."""
        return safe(audio.narrate, text, name, voice, speed)

    @app.tool(name="music_bed")
    def music_bed_tool(mood: str, seconds: float, name: str = "music") -> dict:
        """A music bed composed in code, no licence needed: audio/<name>.wav. Moods: mysterious, playful, epic, tense, warm."""
        return safe(audio.music_bed, mood, seconds, name)

    @app.tool(name="sound_effect")
    def sound_effect_tool(kind: str, name: str = "") -> dict:
        """A sound effect made in code: audio/sfx-<kind>.wav. Kinds: whoosh (cuts), pop (text, small reveals),
        boom (big reveal, title), ding (fact, number), tick (clock, counting), riser (build-up), crowd, drumroll."""
        return safe(audio.sound_effect, kind, name)

    @app.tool(name="mix_audio")
    def mix_audio_tool(voice: str, name: str = "final", music: str = "", effects: list[dict] | None = None,
                       music_db: float = -14.0) -> dict:
        """Mix the soundtrack: voice on top, music looped and lowered under the voice (music_db, -14 default), and
        effects as [{"file": "audio/sfx-whoosh.wav", "at": 3.2, "db": -6}]. Writes audio/<name>.m4a, voice length."""
        return safe(audio.mix_audio, voice, name, music, effects or [], music_db)

    app.run()


if __name__ == "__main__":
    main()
