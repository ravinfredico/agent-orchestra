# Doubling money: a cartoon Short made by ChaCha

"Uangmu Dobel Tiap Hari": what if your money doubled every day, starting at Rp1.000?
Made with the `cartoon-short` playbook on 2026-12-01. Total cost about $2.50 of plan usage.

| File | What | Made by |
|---|---|---|
| `script.md`, `cast.md` | 12-shot script (48.5 s) and 3 characters | writer (first run) |
| `assets/characters/`, `assets/sets/` | character sheets and set previews | designer (sonnet); user said GO |
| `src/` | the Remotion + three code: characters, sets, the 12 shots | designer and animator |
| `short.mp4` | the final render, 1080x1920, 30 fps, Kokoro narration + music + effects (compressed copy) | animator (sonnet), sound designer (haiku) |

To render it again, put `src/` in a Remotion 4.0.547 project with `@remotion/three`, three 0.178 and
`@react-three/fiber` 9, add `public/final.m4a` from a sound run, and run
`npx remotion render Short out/short.mp4 --gl=swangle`.

Verdict: everything works end to end, but the look is basic (stiff characters drawn from simple shapes,
little motion). The checker only checks facts, not taste. See HANDOVER "Next session".
