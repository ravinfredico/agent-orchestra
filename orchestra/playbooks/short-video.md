---
id: short-video
title: Short videos (TikTok, Reels, Shorts)
when: Make short vertical videos end to end: trends, scripts, voiceover, render, saved to the studio for the user to post.
---
## Steps
1. In parallel (`assign_tasks`): a trend scout (`web`, haiku) writes `trends.md`; if `tiktok` is
   offered, an analyst (`tiktok`, haiku) reads recent post stats into `stats.md` with 3 lessons.
2. A script writer (`files.read`, `files.write`, sonnet) writes one file per video in `scripts/`:
   a hook that lands in 2 seconds, the voiceover text, on-screen captions, the post caption, hashtags.
   It depends on step 1 and follows the lessons and the team memory.
3. Voiceover: if `video` is offered (free, no key), a voice agent (`video`, `files.read`, haiku) calls
   `voiceover` for each script: `audio/<slug>.mp3` plus `audio/<slug>.srt` with captions timed to the
   words. Pick one voice for the whole batch (`en-US-AndrewNeural` by default, `id-ID-ArdiNeural` or
   `id-ID-GadisNeural` for Indonesian). Only if `video` is missing and `elevenlabs` is offered, use
   ElevenLabs (paid). Without either, skip audio and say so.
4. Render: if `video` is offered, the same agent (or an editor, haiku) calls `render_video` with the
   mp3, the .srt and a background image or clip from the workspace (or a plain color) into
   `videos/<slug>.mp4` at 1080x1920. No Shell needed; ffmpeg only, fine on a 2 GB machine. Remotion
   (`shell`, `npx remotion render`) is only for fancy motion graphics, needs Shell and about 4 GB RAM.
   Without a render tool, skip the mp4 and say the render is missing.
5. Studio: for every video, write `videos/<slug>.md` next to the mp4: `# <title>`, a line
   `Caption: <post caption>`, then the hashtags. The app's Studio page lists these pairs so the user
   can copy the caption, download the video and post it by hand. The user posts by hand: don't post
   or upload unless they ask in this run and `tiktok` is offered (it asks first; never retry a denial).

## Done-when templates
- trends: "trends.md lists 8 trends with a sound each and marks 3 picks"
- scripts: "scripts/ has N files; each hook is under 2 seconds of speech; each has a caption and 5 hashtags"
- voiceover: "audio/ has one mp3 per script"
- voiceover captions: "audio/ has one .srt per mp3"
- render: "videos/ has N mp4 files, each 1080x1920 and under 30 seconds"
- studio: "videos/ has a .md card per video with a title, a Caption: line and hashtags"

## Cheap checks
- `{"type": "file_count", "glob": "scripts/*.md", "min": N}` and the same for `audio/*.mp3`, `videos/*.mp4`,
  `videos/*.md`.
- With shell: `{"type": "command", "run": "ffprobe -v error -show_entries format=duration -of csv=p=0 videos/<slug>.mp4"}`
  proves the file is a real video. Leave hooks, tone and quality to the model checker.

## Pitfalls
- To wait for a background command, wait on its PID (`wait $PID`, or `while kill -0 $PID`), never `pgrep -f "<words>"`: it matches the waiting loop's own command line and never ends.
- Rendering needs network for npm. Shell runs sandboxed: the run's allowed domains must include
  `registry.npmjs.org` (and `fonts.googleapis.com` if the template uses Google Fonts).
- Prefer `video` for voice and render: it is free. ElevenLabs uses the user's credits: one voiceover
  per script, no retakes unless the checker fails it.
- Edge voices are an unofficial free service: if `voiceover` returns an error twice, stop and report
  it instead of retrying.
- Render one video at a time: the host may have only 2 GB of RAM.
- 3D cartoon shorts (Remotion + Three.js, flat 2D characters in 3D sets): render stills first and check them, then the full video with `--gl=swangle` when there is no GPU. A 47 s, 9-shot video rendered in about 10 minutes on CPU.
- Never reuse other creators' audio files unless the trend allows it.
- Without a TikTok token there are no stats: use the team memory (what the user said worked) instead.
