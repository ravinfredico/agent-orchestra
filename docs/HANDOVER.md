# Handover: ChaCha PA

Last updated: 2026-12-01, evening (M12 cartoon pipeline pieces, live team runs, engine fixes). Read this first in a new session, then `AGENTS.md`.

## Where things are
| What | Where |
|---|---|
| `main` | Has v1 (PRs #2 and #3). Everything from M7 on is only on `feat/chacha-pa`; the user merges when ready. |
| Working branch | `feat/chacha-pa`. |
| Docs-only branch | `claude/adoring-wright-xydai5`: old, docs up to the implementation plan. |
| Demo video | `docs/media/chacha-pa-demo.mp4` (97 s, voiceover), README GIF `docs/media/chacha-pa-demo-preview.gif`, source `demo-video/`. |
| Design canvas | https://claude.ai/artifact/1VhNwtUMKpMpNrVvbyhNUS (private to the user). Page "Screens" has 13 screens plus the `M7-Cheaper`, `M8-Teams`, `M6-Replay` and `M9-Builder` sheets (tier chip, cheap checks, Cheap preset, parallel cards, usage by agent and model). Page "Style & components" has the Thread sheet and the Character component. |
| Decisions | `docs/PLAN.md` |
| Plan and progress | `docs/IMPLEMENTATION.md` (Progress table at the top) |

## What's built (tested offline; live checks below)
- **Engine (`orchestra/`):**
  - Event log with `seq`, plus listeners.
  - Task titles and short checker reasons.
  - Tool catalog (`tools.catalog.json` + `plugins/`): builtins, Playwright browser, Gmail, Calendar.
  - Approvals for outward tools.
  - SDK sandbox for shell.
  - Stop, crash kinds, continue and follow-up.
  - Playbooks (`orchestra/playbooks/*.md`, read with `read_playbook`).
- **Server (`server/`):**
  - FastAPI with several runs at once, and SSE that replays from `Last-Event-ID`.
  - SQLite index with search.
  - Files, zip and delete.
  - `APP_TOKEN` auth and a host guard.
  - `/api/status` for widgets.
  - Recovery marks unfinished runs `interrupted`.
- **Web (`web/`):** React 19 + Vite + TypeScript, matching the canvas:
  - new run with Options (playbook, connectors and plugins)
  - live thread with characters, task cards, approvals and outcomes
  - history, file viewer
  - dark and light themes, phone layout
- **M7 (after v1), done offline:**
  - model tier per agent and task (haiku, sonnet, opus) with a reason; a failed try steps up one tier, once, up to `max_tier`
  - cheap checks (`orchestra/checks.py`) before the model checker; `checks_only` skips it
  - Options: Default and Cheap presets, highest model, tries, steps, max tasks, tasks at once
  - `assign_tasks`: parallel batches with `depends_on` and `owns`, one task per agent at a time
  - usage by agent and by model in the rail
- **M8 (after v1), done offline:** saved teams (`server/teams.py`, `teams/<id>/`), members created up
  front, memory in the first prompt plus a line per finished run, triggers (room message, schedule,
  secret webhook), steering (message a running orchestrator, also from the run page), team room,
  team editor, Teams in the sidebar.
- **Claude connectors (the main direction):** teams use the user's claude.ai connectors (Figma, Gmail,
  Notion, Slack…). `orchestra/connectors.py` finds them with `claude mcp list`; each agent sees only
  its own; reads are free, everything else asks. Built on Claude Code's docs, not yet checked live.
- **Video-team tools (PRD section 13, "Making the TikTok team real"):** `elevenlabs` and `tiktok`
  catalog entries, `mcp_servers/tiktok.py`, `short-video` playbook. Need `ELEVENLABS_API_KEY` (+ uv)
  and `TIKTOK_ACCESS_TOKEN` in `.env`; not tried live yet.
- **M9 team builder (done offline):** `/teams/new` takes one message ("I want a marketing team") and
  shows a proposal: members, tiers, tools (lock = asks first), schedule, outputs, approvals, setup steps
  ("Connect Gmail at claude.ai", "Sign in to Slack: /mcp") and up to 2 questions. Save, or Edit before
  saving (the M8 editor, prefilled). `orchestra/builder.py`, `POST /api/teams/propose`. Real mode: one
  sonnet call, no tools. Demo mode: marketing team (TikTok for video words, stocks for watchlist words), and a marketing team run
  (Notion research, posts, Figma visuals with approval, plan and newsletter; Slack skipped as signed out).
- **Stocks team (9.3, done offline):** scout (news), analyst (prices, earnings dates; a market-data API is
  a setup step), writer (brief). Alerts through the webhook. The builder always refuses trading and
  payment tools and adds a never-trade rule to finance teams; the demo checker rejects a brief that says
  "buy" and the brief ends "Not financial advice."
- **M10 video studio (done offline):** `/teams/<id>/studio` lists the videos a team saved
  (`videos/<name>.mp4` + `videos/<name>.md` with title, `Caption:` line, hashtags): play, Copy caption
  (caption plus hashtags), Download, Open script, Mark posted / Undo. "Script only" when no mp4. Room
  and Studio tabs show for video teams. `server/studio.py`. The TikTok team and the `short-video`
  playbook save to the studio and never post.
- **Free video tool (2026-12-01):** catalog id `video` (`mcp_servers/video.py` over `studio/media.py`):
  Edge TTS voices (free, no key, unofficial service) with word-timed captions, and ffmpeg renders at
  1080x1920 with captions in the middle. No Shell, no Remotion; fits a 2 GB VPS. ElevenLabs is optional.
- **M11 Studio (2026-12-01):** `/studio`, "Studio" in the sidebar. Type a topic, pick a count and a style,
  press Make: one sonnet call writes the scripts and picks a voice per script, then free voice, render and
  cards. Stats, live jobs (Stop/Retry), videos (copy, download, mark posted), styles learned from 1-3
  example videos (upload, or a TikTok link as best effort; ffmpeg + local faster-whisper + one haiku
  call write `style.md`), 4 built-in styles, a day-and-time schedule, an ntfy push when ready. Standalone
  package `studio/` (no orchestrator imports) so it can become its own app later. Data in `studio-data/`.
- **VPS hosting (2026-12-01, built, not yet run on the VPS):** `deploy/setup-ubuntu.sh`, `deploy/chacha-pa.service`,
  `deploy/update.sh`, Cloudflare Tunnel or Caddy, guide in `docs/HOSTING.md` (Tencent Cloud, Ubuntu 24.04, 2 GB).
- **M12 cartoon story videos (2026-12-01, in progress):** the user's target is TikTok-style animated story
  Shorts: flat 2D characters in 3D sets built in code (Remotion + Three.js), hook first, scene-by-scene camera.
  Built and tested offline:
  - `ask_user`: an orchestrator tool that stops for your OK with files (pick an idea, approve characters).
    One stop at a time; goes with the recommendation after 115 min or when nobody watches. Shows as an
    "orchestrator asks you" card with thumbnails and Go / Not yet; your typed message rides along.
  - Images and videos workers write show as thumbnails in the live thread; the file viewer shows them;
    media streams at any size. Canvas sheet `M12-Media-Approvals`.
  - Free sound (`studio/audio.py`, in the `video` tool): Kokoro narration on the CPU (natural, English only,
    model in `~/.cache/chacha/kokoro`, setup script downloads it), music beds and sound effects composed in
    code, an ffmpeg mix that ducks music under the voice. Edge voices stay as the fallback (and for Indonesian).
  - `cartoon-short` playbook: ideas + hooks (ask you) → scene-by-scene script → characters and sets (ask you)
    → voice, music, effects → camera and render, with character design rules and pitfalls.
  - Prototypes (not committed, scratch only): a Remotion puppet test and a Three.js street test.
- **M6 replay page:** `web/src/replay/`, built with `npm run build:replay`, published by
  `.github/workflows/replay-pages.yml` once Pages is turned on (Settings → Pages → Source: GitHub Actions).
- **Tests:** 209 pytest, 54 Vitest, type-checked, a11y audit clean (run `npm run a11y` again after the M12 UI).

## How to run
```bash
pip install -r requirements.txt
```
```bash
cd web && npm install && npm run build && cd ..
```
```bash
python -m server --fake
```
`--fake` plays a scripted run with no model calls. It picks the scenario from the task text:
marketing teams play the 4-member marketing team; stocks or watchlist teams play the 3-member stocks desk; TikTok or video tasks and teams play a 5-member TikTok team (trends and stats in parallel, scripts, renders,
posting with approval);
build-style tasks ("build", "app", "tests"…) play a developer + tester building a todo CLI whose
tests really pass (`orchestra/demo_files/`); anything else plays the e-wallet research report.
Drop `--fake` to use the real Claude plan login.
Open http://127.0.0.1:8000.

## Live checks (2026-11-28, from a cloud session, Cheap caps, about $0.15 in total)
The `claude` CLI in the cloud container is signed in, so live runs work there (`python -m server
--port 8001`, real mode). What happened:
| Check | Result |
|---|---|
| Cheap run (two files, then an index) | Passed, $0.04. Haiku tier with a reason, `assign_tasks` with `depends_on`, cheap checks. Fixed: `checks_only` with only `file_exists` is now ignored (content wasn't judged); the prompt now says parallel tasks need different agents (it used one agent, so nothing ran at once). |
| Real team proposal ("business advisory team for my coffee shop") | Passed, 11 s, $0.02. 3 members, a Monday slot, 2 questions, a correct "turn on Shell" setup step. |
| Team run + mid-run message | Passed, $0.09. The message steered the run (`steered: true`), the saved notes were used, memory got a line. |
| Connectors | Not checkable here: this container has no claude.ai connectors (`claude mcp list` shows only `plugin:` servers). Still needs the user's laptop or VPS. |
Small leftover seen: the room shows the final answer twice (the orchestrator's last message and the
`finished` result).

## Live checks (2026-12-01, cloud session, about $0.02)
| Check | Result |
|---|---|
| Free voice + render (`video` tool) | Passed: real Edge voice, 6 s 1080x1920 mp4. |
| Studio: learn a style from one example | Passed, $0.002 (haiku read 6 frames and wrote an accurate guide). |
| Real team run: analyse a 6-min TikTok tutorial and plan how ChaCha would copy it | First try gave up after 100 s: `assign_task` ran past the CLI's tool time limit and the engine nudged out while the worker was busy. Fixed (`MCP_TOOL_TIMEOUT` 2 h, wait for busy workers) and passed on the rerun: 2 agents, the checker caught a wrong scene-cut count, $0.62, 5 min. Also found Shell ran unsandboxed (no bubblewrap/socat); the setup script now installs them. |
| Real team run: make one 3D cartoon Short (Remotion + Three.js), agents design their own cast and sets | Passed, $0.50, 32 min: "The Dancing Plague of 1518", 47 s, 9 shots, free voice. Found: a CLI message over the SDK's 1 MB buffer crashed a worker (fixed: 32 MB buffer); a worker's `pgrep -f` wait loop matched itself and hung until stopped by hand (playbook pitfall added). The orchestrator replaced failed tasks and finished. |
| Studio: 1-video job, POV style, Indonesian topic | Passed, $0.015: Indonesian script, picked `id-ID-ArdiNeural`, 27 s mp4. Fixed: real mode had no runner (now falls back to `run_agent`). |

## Live team runs (2026-12-01, cloud session)
| Run | Result |
|---|---|
| Make a 3D cartoon Short, agents design everything ("Dancing Plague of 1518") | Finished, $0.50, 32 min, 47 s video. The user's verdict: sound bad, characters weak, no hook, story dull, script too thin. That feedback became M12 (stages, stops, Kokoro, playbook). |
| Same with the `cartoon-short` playbook and the user's own idea | Story stop worked (the user's idea replaced the 8 suggestions). Script and cast passed (saved in `docs/examples/doubling-money/`). Then the **Claude plan session limit** hit during the character stage; the run ended "gave up". $0.69. |
| Resume doubling-money from the saved script (2026-12-01) | Designer (sonnet) built 3 character sheets and 5 sets in Remotion + three; checks and checker passed. The orchestrator asked about the characters **and** started sound in parallel; its turn ended before the answer, so the engine nudged 3 times and it finished without the render ($0.87). Fixed: an open `ask_user` counts as busy. User said GO; stage 5 ran as its own run: 12 shots, two checker rounds (a wrong caption, a cropped shot), then a passing render ($1.62). Saved in `docs/examples/doubling-money/` with the video. Works end to end, but the user found the look poor. |

## Next session: start here
Done 2026-12-01 (second session): plan-limit stop (`orchestra/limits.py`, `run_failed` kind `limit` + `resets`,
Continue button), `ask_user` tightened (no progress or keep-waiting questions, max 4 stops, call it alone), an open
`ask_user` counts as busy (the engine waits for the answer and passes it back; `finish` refuses meanwhile), and a
stuck-worker watchdog (`stall_minutes`, default 20). The doubling-money video resumed live: characters, sets and
sound passed (the user approved the characters), then a stage-5 run for camera and render (see Live runs).

1. **Make the Shorts look good** (the user thinks ChaCha can, with better guidance): the first video is stiff and
   flat. Raise the bar in `cartoon-short`: motion in every shot, characters that move and talk (mouth with
   narration), depth and light, richer camera moves. Add a taste check that looks at frames and fails flat or
   static shots, not only facts. Consider illustrated character images instead of shapes drawn in code.
2. Run `npm run a11y` for the M12 UI and update DESIGN.md (T6 media, ask card) and ARCHITECTURE.md
   (`approval_requested` gains `question`, `files`, `recommendation`; `ask_user` tool).
3. A real plan-limit hit hasn't been seen since the fix: check the run ends `run_failed` kind `limit` with the reset time.
4. Hosting on the VPS, then watch runs from the phone (a Cloudflare quick tunnel can't connect from cloud sessions).

## How the live runs were set up (cloud session)
- `pip install -r requirements.txt -r requirements-studio.txt`, `apt-get install -y bubblewrap socat` (sandbox; the
  Ubuntu mirrors failed through the proxy on 2026-12-01, so that run was unsandboxed with the user's OK),
  Kokoro files into `~/.cache/chacha/kokoro` (URLs in `studio/audio.py`).
- A project folder under `REPOS_ROOT` with `ref/` (notes + frames) and `template/` (Remotion 4.0.547,
  @remotion/three, three 0.178, @react-three/fiber 9, React 19, `node_modules` installed, git-ignored). Render
  with `--gl=swangle` and the headless shell in `/opt/pw-browsers/`.
- `APP_TOKEN=... REPOS_ROOT=... SSL_CERT_FILE=/root/.ccr/ca-bundle.crt python -m server --port 8001 --runs-dir <scratch>`,
  then `POST /api/runs` with `playbook: cartoon-short`, `allow_bash: true`, `catalog: ["video"]`, `repo: <folder>`,
  Cheap tiers, `max_cost` 3. Answer stops with `POST /api/runs/<id>/approvals/<ap>` only with the user's OK.

## What's missing (as of 2026-12-01)
### A. Can be built in a cloud session
1. **Re-render the demo video** (`demo-video/`) with teams, the builder and the studio (ask first).
2. **Split the studio into its own app** (the user wants this later): move `studio/`, `web/src/pages/Studio.tsx`
   and a small server out. Nothing in `studio/` imports the orchestrator.
3. **Background images or clips for studio videos** (now plain colours): e.g. Pexels (free key) as one setting.

### B. Needs the user's machine or the VPS
4. **Run the hosting on the VPS** (the user does this in another session): `docs/HOSTING.md`. Pick a
   supported region (Jakarta or Singapore; not mainland China or Hong Kong).
5. **Connectors live check (task 1.13):** `claude mcp list` shows `claude.ai ...` connectors; Options
   lists them; a worker uses one; a write asks.
6. **Studio on the VPS:** a real example upload with faster-whisper (first use downloads the "tiny" model),
   and a TikTok link (often blocked from servers; upload is the fallback).
7. **Screen reader pass** (NVDA on Windows) on a live run.
8. **Phone widgets on real phones** (after hosting).

### C. User, one time
9. **Turn on GitHub Pages** (Settings → Pages → Source: "GitHub Actions") for the replay page.

### Dropped (user, 2026-11-28)
- Demo-mode builder gap: the user doesn't need demo mode. It stays only for tests and offline checks.
- TikTok token refresh (9.2b) and TikTok posting: no token; the user posts by hand from the studio.
- ElevenLabs (2026-12-01): the user doesn't want to pay; the free `video` tool replaces it (entry kept, optional).
- Room shows the final answer twice (A2): fixed 2026-12-01.

### Later (not committed)
Docker sandbox per agent, OpenRouter models (own API key), repo diff view.

## Decided (don't re-ask)
- Sign-in: the app never touches logins; it runs the user's installed Claude Code. Self-hosted, open
  source. Plan login for personal use; API key for anyone who shares, hosts or automates heavily
  (README "Sign-in and terms"). Never add login code.
- After v1: parallel agents; the orchestrator picks the cheapest model tier per task; teams for any
  goal from one message; teams are always on but only spend usage on triggers; TikTok team does
  ideas, scripts and rendered videos saved to the studio (you post by hand); stocks team never trades.
- Teams are built around the user's claude.ai connectors (TikTok is just one example).
- Teams: no daily cap; room messages steer a running team; schedules use the team's time zone.
- Decided 2026-11-28: host on a **VPS**; teams keep the **plan login**; TikTok is posted **by hand**
  from the studio (no TikTok API, no token); stocks teams take the market from the prompt (US or
  Indonesia), with web search as the data source.
- **Terms note (flag it again before hosting):** Anthropic's docs point to an API key for a server
  (PRD section 11 risk). The user chose plan login on the VPS; recheck Anthropic's current terms
  before the hosting milestone and switch to `ANTHROPIC_API_KEY` if needed (no code change).
- Product name is **ChaCha PA**. Design direction is Thread with agents as characters, minimal like
  Grok-style chat apps.
- Runs use the **Claude Pro plan login**, not API billing (also on the VPS, see the terms note above).
- Hosting: a VPS behind Cloudflare Tunnel + Access.
- Several runs at once. Stop cancels immediately. A server restart marks runs interrupted.
- Notifications: ntfy push + home-screen widget on both iPhone and Android.
- Live detail: events + one activity line per worker. A usage meter that jumps is fine.
- Repos when hosted: allowlisted folder (`REPOS_ROOT`) now, Docker later.
- History actions: delete, zip, rerun with edits.
- Extras kept: task titles, "Continue with $X more", follow-up box, plan-mode indicator.
- Claude only in v1; OpenRouter later.
- Outward actions always ask first.
- Agents can be any role.
- Borrowed from Lauren Tan: orchestrator playbooks, and pstack for development.

- Decided 2026-12-01: VPS is **Tencent Cloud, Ubuntu 24.04, 2 GB RAM**, plan login. Voice is **free Edge
  TTS**, picked **per script**. The studio is **its own section now and its own app later** (finish
  ChaCha first). Examples come by **upload and TikTok link**; transcripts with **local faster-whisper**.
  Terms recheck (2026-12-01): Anthropic's "Use the Claude Agent SDK with your Claude plan" covers your
  own use; products for others still need an API key.

## Gotchas
- **The user is on Windows** (PowerShell). `py` is not installed there; use `python`. The app has
  run on Windows once (first live run, fine). Watch for path and sandbox issues in new features.
- **Usage burns fast** for the user. Keep sessions short, prefer Sonnet for routine work, and suggest
  haiku workers and low caps for test runs.
- **pstack** (`.claude/settings.json`) loads from the next session on. Its hook routes multi-file work
  to `pstack:poteto-mode`. AGENTS.md wins on conflicts.
- **Figma:** the connected Figma account is **not the user's**. Don't publish to Figma until they confirm
  their account.
- **Design first:** work goes in the Claude Design canvas, then code. No hand-made HTML prototypes.
- **Questions:** ask with AskUserQuestion, giving concrete options.
- **Decided in M9 (defaults, change if you disagree):** proposals use one sonnet call; question answers
  go into notes without a second call; a missing connector is saved as the member's `wants`, never as a tool.
- **Decided in M7:** check commands run only when shell is on; opus step-up is allowed by default (Cheap caps at sonnet); canvas first for UI.
- **Commits:** gate them on the test exit code. Piping pytest through `tail` hid a failure once.
- **New event type:** update ARCHITECTURE section 7, the DESIGN event map, `server/summary.py`,
  `web/src/state/reducer.ts`, then run `python scripts/make_fixtures.py`.
- **CSS:** prefix state classes (`pip-done`). A generic `.empty` class once broke the task cards.
- **UI changes:** check them in a browser with Playwright at 1440 and 390 px before calling them done.
- **`web/dist`** is not committed. Build it before `python -m server` serves the app.

## Handover prompt (paste into a new session)
```
You're continuing ChaCha PA in ravinfredico/agent-orchestra. Work on branch feat/chacha-pa
(main only has v1). First fetch the branch, then read docs/HANDOVER.md (start at "Next session:
start here"), then AGENTS.md.

State: M1 to M11 done; M12 (animated story Shorts: 2D characters in 3D sets, Remotion + Three.js) is in
progress: ask_user stops, media in the live thread, free Kokoro narration + music + effects, and the
cartoon-short playbook are built and tested (209 pytest, 54 Vitest). A live run with my idea ("what if
your money doubled every day, starting at Rp1.000, what food can you buy") got through story and script
(docs/examples/doubling-money/) and then hit my Claude plan's session limit.

Task: 1) make the engine stop cleanly on the plan limit (run_failed kind limit, reset time, Continue);
2) tighten ask_user; 3) resume the doubling-money video from the saved script and cast, asking me at
the character stop; 4) a stuck-worker watchdog. I'm on Windows, my usage burns fast: keep it lean.

Follow AGENTS.md: tests for new logic, pytest before every commit, update the docs, list doc changes
at the end. Ask me (with options) before anything only I can decide. Push to feat/chacha-pa; don't
merge to main or open a PR unless I ask.
```
