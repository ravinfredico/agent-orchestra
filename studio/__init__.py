"""The video studio (M11): makes short vertical videos from a topic, following a style.

Standalone on purpose: nothing here imports the orchestrator, so the studio can move to its own app
later. The host gives it one function, `ask`, that makes a single Claude call (see `pipeline.Ask`).

  media.py     free voice (Edge TTS), word-timed captions, ffmpeg renders
  styles.py    built-in styles and "learn a style from example videos"
  pipeline.py  one job: scripts (one Claude call) -> voice -> render -> studio cards
  store.py     folders on disk: styles, jobs, posted marks, schedule, stats
"""
