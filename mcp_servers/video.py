"""MCP server for the free video tools (catalog id `video`). The work is in studio/media.py.

    python mcp_servers/video.py      # stdio; the catalog starts it for agents, in the agent's workspace
"""

from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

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

    app.run()


if __name__ == "__main__":
    main()
