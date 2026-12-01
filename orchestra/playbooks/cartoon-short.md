---
id: cartoon-short
title: Cartoon story short (3D sets, 2D characters)
when: Make an animated story Short (TikTok, Reels, Shorts) with flat 2D characters in 3D sets built in code, a hook, narration, music and camera moves.
---
## Steps
Five stages, each its own agent and task. Stop twice for the user's OK with `ask_user`.

1. **Ideas and hook** (story researcher: `web`, `files.write`, sonnet). `ideas.md`: 8 true, surprising
   stories, each scored 1-5 on surprise, how visual it is, how well documented, and emotion. The best 3 get
   3 hooks each (a shock line, a question, or the ending first). Then **ask_user**: "Pick a story", files
   `["ideas.md"]`, with your recommendation. Follow their answer and any message.
2. **Script, scene by scene** (writer: `files.read`, `files.write`, sonnet). `script.md`, 40-50 s, 8-12 shots.
   Each shot: number, seconds, narration, on-screen caption (1-3 words), framing (wide, medium, close),
   camera move (push-in, pull-out, track left or right, orbit, crane up, whip pan, hold), who is in it, their
   action and expression, the set, a sound effect, a music cue. Shot 1 shows the hook within 2 seconds
   (the payoff, not a setup). A re-hook every 8-10 s (a twist, a number, a question). End on a twist or a
   question for comments. `cast.md`: 2-4 characters with a clear silhouette, proportions, hex colours,
   outfit, one prop, and 4 expressions.
3. **Characters and sets** (designer: `shell`, `files.read`, `files.write`, sonnet). In `template/`: one
   component per character (props: expression, pose, mouth open) and one per set. Render character sheets
   (front, three-quarter, the 4 expressions) to `assets/characters/<name>.png` and one preview per set to
   `assets/sets/<name>.png`. Compare with the reference frames if there are any. Then **ask_user**: "Do these
   characters work?", files = the PNGs. Fix what the user says before going on.
4. **Voice, music, sound** (sound designer: `video`, `files.read`, `files.write`, haiku). `narrate` the
   script (Kokoro; pick the voice that fits the story) and keep its sentence times in `audio/timing.json`.
   `music_bed` in the script's mood, `sound_effect` for each cue, then `mix_audio` to `audio/final.m4a`
   with effects at the shots' start seconds.
5. **Camera and render** (animator: `shell`, `files.read`, `files.write`, sonnet). Build the shots from the
   script with the sentence times from `audio/timing.json`, using the approved characters and sets. Render one
   still per shot to `out/storyboard/` and fix camera problems first. Then render the full video (720x1280,
   `--gl=swangle` with no GPU), add `audio/final.m4a`, and check the finished mp4 by pulling frames from it
   (not only stills). Save `videos/<slug>.mp4` and `videos/<slug>.md` (`# Title`, `Caption: ...`, 5 hashtags).

Split stage 5 into two tasks if it is long: (a) shots plus storyboard stills, (b) full render and audio.

## Character design rules
- Big heads (about 40% of the height), thick dark outlines, big expressive eyes and brows, simple shapes.
- Each character has its own silhouette and colour, so it reads at phone size.
- Expressions change with the story beat; mouths move while they speak.
- One component per character, reused in every shot, so they never change between shots.

## Done-when templates
- ideas: "ideas.md has 8 scored stories; the top 3 have 3 hooks each"
- script: "script.md has 8-12 shots, each with seconds, narration, caption, framing, camera move, action, set, sound; shot 1 has the hook within 2 s"
- assets: "assets/characters/ has a PNG sheet per character in cast.md; assets/sets/ has a PNG per set"
- sound: "audio/final.m4a exists, 40-50 s; audio/timing.json has a start and end per sentence"
- render: "videos/<slug>.mp4 is 720x1280, 40-50 s, with audio; videos/<slug>.md has a title, a Caption: line and 5 hashtags"

## Cheap checks
- `{"type": "file_count", "glob": "assets/characters/*.png", "min": 2}`
- `{"type": "command", "run": "ffprobe -v error -show_entries format=duration -of csv=p=0 audio/final.m4a"}`
- `{"type": "command", "run": "ffprobe -v error -show_entries stream=width,height -of csv=p=0 videos/<slug>.mp4"}`

## Pitfalls
- To wait for a background command, wait on its PID (`wait $PID`, or `while kill -0 $PID`), never `pgrep -f "<words>"`: it matches the waiting loop's own command line and never ends.
- Ask the user only at the two stops above. Don't ask for anything else.
- Put audio in `template/public/` and load it with `staticFile()`; or add it after the render with ffmpeg.
- One render at a time. A 47 s, 9-shot video renders in about 10 minutes on CPU.
- Keep each worker task under about 40 turns: a single "build everything" task runs out of steps.
- Never copy the reference creator's story, words, characters or audio. Copy only the style.
