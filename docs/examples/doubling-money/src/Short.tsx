import React from 'react'
import { AbsoluteFill, Audio, Sequence, interpolate, spring, staticFile, useCurrentFrame, useVideoConfig, Easing } from 'remotion'
import timing from './timing.json'
import { StreetStall } from './sets/StreetStall'
import { WarungBuSri } from './sets/WarungBuSri'
import { Pasar } from './sets/Pasar'
import { Restaurant } from './sets/Restaurant'
import { FoodEmpire } from './sets/FoodEmpire'
import { Dimas } from './chars/Dimas'
import { BuSri } from './chars/BuSri'
import { BangJoko } from './chars/BangJoko'
import type { Pose } from './chars/common'

export const FPS = 30
// ---- shot timing derived from audio/timing.json (shot start = first sentence of that shot; end = next shot start) ----
const starts: number[] = []
for (let s = 1; s <= 12; s++) starts.push(Math.min(...timing.sentences.filter((x) => x.shot === s).map((x) => x.start)))
export const SHOTS_T = starts.map((st, i) => {
  const from = Math.round(st * FPS)
  const to = i === 11 ? Math.round(timing.total_seconds * FPS) : Math.round(starts[i + 1] * FPS)
  return { from, dur: to - from }
})
export const TOTAL_FRAMES = Math.round(timing.total_seconds * FPS)

const fmt = (n: number) => 'Rp' + Math.round(n).toString().replace(/\B(?=(\d{3})+(?!\d))/g, '.')
const SETS = { street: StreetStall, warung: WarungBuSri, pasar: Pasar, resto: Restaurant, empire: FoodEmpire }
const FONT = 'Arial Black, Arial, sans-serif'
const clamp = { extrapolateLeft: 'clamp', extrapolateRight: 'clamp' } as const
const ease = Easing.inOut(Easing.cubic)

type Cam = { s: number; x: number; y: number; r?: number; ox?: string; oy?: string; blur?: number }
// ---------- characters ----------
type Who = 'dimas' | 'busri' | 'joko'
const Char: React.FC<{ who: Who; x: number; bottom: number; h: number; expr?: number; pose?: Pose; flip?: boolean; bob?: number; delay?: number }> = ({ who, x, bottom, h, expr = 0, pose = 'front', flip, bob = 14, delay = 0 }) => {
  const f = useCurrentFrame()
  const C = who === 'dimas' ? Dimas : who === 'busri' ? BuSri : BangJoko
  const w = h * 400 / 680
  const y = -Math.abs(Math.sin((f + delay) / 5)) * bob
  return (
    <div style={{ position: 'absolute', left: x - w / 2, bottom, width: w, height: h, transform: `translateY(${y}px) scaleX(${flip ? -1 : 1})` }}>
      <C expression={expr} pose={pose} />
    </div>
  )
}
const Kid: React.FC<{ x: number; bottom: number; h: number; c: string; delay?: number }> = ({ x, bottom, h, c, delay = 0 }) => {
  const f = useCurrentFrame()
  const y = -Math.abs(Math.sin((f + delay) / 4)) * 20
  return (
    <div style={{ position: 'absolute', left: x - h * 0.2, bottom: bottom - y * -1, width: h * 0.4, height: h, transform: `translateY(${y}px)` }}>
      <div style={{ position: 'absolute', top: 0, left: '15%', width: '70%', height: h * 0.28, borderRadius: '50%', background: '#c68642', border: '5px solid #1a1212' }} />
      <div style={{ position: 'absolute', top: h * 0.3, left: 0, width: '100%', height: h * 0.45, borderRadius: 24, background: c, border: '5px solid #1a1212' }} />
      <div style={{ position: 'absolute', top: h * 0.74, left: '12%', width: '76%', height: h * 0.26, background: '#264653', border: '5px solid #1a1212' }} />
    </div>
  )
}
const Box: React.FC<{ x: number; y: number; w: number; h: number; c: string; r?: number; rot?: number; border?: boolean; children?: React.ReactNode; style?: React.CSSProperties }> = ({ x, y, w, h, c, r = 12, rot = 0, border = true, children, style }) => (
  <div style={{ position: 'absolute', left: x, top: y, width: w, height: h, background: c, borderRadius: r, transform: `rotate(${rot}deg)`, border: border ? '6px solid #1a1212' : undefined, boxSizing: 'border-box', display: 'flex', alignItems: 'center', justifyContent: 'center', fontFamily: FONT, fontWeight: 900, ...style }}>{children}</div>
)
const Note: React.FC<{ x: number; y: number; w: number; rot?: number }> = ({ x, y, w, rot = -8 }) => (
  <Box x={x} y={y} w={w} h={w * 0.5} c="#8FB8A8" rot={rot} r={w * 0.03} style={{ fontSize: w * 0.17, color: '#4a4a4a', border: `${Math.max(4, w * 0.015)}px solid #5d7d70` }}>Rp1.000</Box>
)
const Rain: React.FC<{ kind: 'confetti' | 'coins'; n?: number }> = ({ kind, n = 40 }) => {
  const f = useCurrentFrame()
  return (
    <>
      {Array.from({ length: n }).map((_, i) => {
        const sp = 9 + ((i * 7) % 9)
        const x = (i * 197) % 1080
        const y = (((f * sp + i * 131) % 2100) - 150)
        const col = kind === 'coins' ? ['#ffd23f', '#f4b400', '#8FB8A8'][i % 3] : ['#e63946', '#2a9d8f', '#ffd166', '#8ecae6', '#c77dff'][i % 5]
        return kind === 'coins' && i % 3 === 2
          ? <div key={i} style={{ position: 'absolute', left: x, top: y, width: 70, height: 36, background: col, border: '4px solid #1a1212', transform: `rotate(${f * 6 + i * 40}deg)` }} />
          : <div key={i} style={{ position: 'absolute', left: x, top: y, width: kind === 'coins' ? 44 : 20, height: kind === 'coins' ? 44 : 32, borderRadius: kind === 'coins' ? '50%' : 4, background: col, border: kind === 'coins' ? '4px solid #9a6b00' : undefined, transform: `rotate(${f * 9 + i * 50}deg)` }} />
      })}
    </>
  )
}
// ---------- caption ----------
const Pill: React.FC<{ children: React.ReactNode; top?: number; bottom?: number; size: number; bg?: string; fg?: string; delay?: number; rot?: number }> = ({ children, top, bottom, size, bg = '#1a1212', fg = '#fff', delay = 0, rot = 0 }) => {
  const f = useCurrentFrame()
  const { fps } = useVideoConfig()
  const sp = spring({ frame: f - delay, fps, config: { damping: 11, stiffness: 160 } })
  return (
    <div style={{ position: 'absolute', left: 0, right: 0, top, bottom, display: 'flex', justifyContent: 'center', transform: `scale(${interpolate(sp, [0, 1], [0.3, 1])}) rotate(${rot}deg)`, opacity: Math.min(1, Math.max(0, sp * 2)) }}>
      <div style={{ background: bg, color: fg, fontFamily: FONT, fontWeight: 900, fontSize: size, padding: '14px 36px', borderRadius: 30, whiteSpace: 'nowrap', border: '6px solid #fff', textAlign: 'center', lineHeight: 1.1 }}>{children}</div>
    </div>
  )
}
const Amount: React.FC<{ text: string; sub?: string }> = ({ text, sub }) => (
  <>
    <Pill top={150} size={text.length > 14 ? 96 : 120} bg="#e63946">{text}</Pill>
    {sub && <Pill top={340} size={56} bg="#1a1212" delay={6}>{sub}</Pill>}
  </>
)

// ---------- shot frame (camera) ----------
const Frame: React.FC<{ set: keyof typeof SETS; cam: Cam; children?: React.ReactNode; bgBlur?: number }> = ({ set, cam, children, bgBlur }) => {
  const S = SETS[set]
  return (
    <AbsoluteFill style={{ overflow: 'hidden', background: '#000' }}>
      <AbsoluteFill style={{ transform: `translate(${cam.x}px, ${cam.y}px) scale(${cam.s}) rotate(${cam.r ?? 0}deg)`, transformOrigin: `${cam.ox ?? '50%'} ${cam.oy ?? '50%'}`, filter: cam.blur || bgBlur ? `blur(${cam.blur ?? bgBlur}px)` : undefined }}>
        <S />
        {children}
      </AbsoluteFill>
    </AbsoluteFill>
  )
}
const useP = (dur: number) => { const f = useCurrentFrame(); return interpolate(f, [0, dur], [0, 1], clamp) }
const shake = (f: number, a: number) => ({ x: Math.sin(f * 7.1) * a, y: Math.cos(f * 9.3) * a })

// ---------- shots ----------
const Shot1: React.FC = () => {
  const f = useCurrentFrame()
  const punch = interpolate(f, [0, 15], [0.4, 1], { ...clamp, easing: Easing.out(Easing.exp) })
  const noteVis = f < 24
  const sk = f > 30 ? shake(f, 9) : { x: 0, y: 0 }
  return (
    <AbsoluteFill style={{ overflow: 'hidden' }}>
      <Frame set="street" cam={{ s: 1.3, x: sk.x, y: sk.y }} bgBlur={14} />
      <div style={{ position: 'absolute', inset: 0, transform: `translate(${sk.x}px,${sk.y}px)` }}><Char who="dimas" x={800} bottom={60} h={800} pose="hold" expr={0} bob={4} /></div>
      {noteVis && <div style={{ position: 'absolute', inset: 0, background: 'rgba(0,0,0,0.35)', opacity: interpolate(f, [16, 24], [1, 0], clamp) }}>
        <div style={{ transform: `scale(${punch * 2.0})`, transformOrigin: '540px 800px' }}><Note x={140} y={620} w={800} rot={-6} /></div>
      </div>}
      <div style={{ position: 'absolute', inset: 0, transform: `translate(${sk.x}px,${sk.y}px)` }}>
        <Pill top={420} size={150} bg="#1a1212" delay={20}>Rp1.000 →</Pill>
        <Pill top={640} size={128} bg="#e63946" delay={30} rot={-3}>Rp537 MILIAR</Pill>
        <Pill top={870} size={50} bg="#ffd166" fg="#1a1212" delay={36}>Day 30 = Rp536.870.912.000</Pill>
      </div>
    </AbsoluteFill>
  )
}
const Shot2: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame(); const p = useP(dur)
  return (
    <>
      <Frame set="street" cam={{ s: 1 + 0.35 * ease(p), x: -80 * p, y: -60 * p, ox: '45%', oy: '75%' }}>
        {[200, 330, 920].map((x, i) => <Kid key={i} x={x} bottom={190 + i * 8} h={330} c={['#e9c46a', '#8ecae6', '#c77dff'][i]} delay={i * 3} />)}
        <Char who="dimas" x={620} bottom={150} h={650} pose="hold" expr={1} />
        <Box x={680} y={1150} w={230} h={260} c="#ffd166" rot={6} r={30} style={{ fontSize: 44 }}>KERUPUK</Box>
        {[0, 1, 2].map((i) => <div key={i} style={{ position: 'absolute', left: 720 + i * 50, top: 1110 - (i % 2) * 20, width: 40, height: 40, borderRadius: '50%', background: ['#e63946', '#2a9d8f', '#c77dff'][i], border: '4px solid #1a1212' }} />)}
      </Frame>
      <Pill top={560} size={64} bg="#fff" fg="#1a1212">Day 4: Rp8.000</Pill>
      <Amount text="Rp8.000" />
    </>
  )
}
const Shot3: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame()
  const pan = interpolate(f, [0, 12], [1, 0], { ...clamp, easing: Easing.out(Easing.cubic) })
  const slow = interpolate(f, [12, dur], [0, 1], clamp)
  return (
    <>
      <Frame set="street" cam={{ s: 1.25 + 0.05 * slow, x: -150 * pan + 60 - 40 * slow, y: -40, ox: '30%', oy: '70%', blur: pan > 0.05 ? pan * 14 : 0 }}>
        <Char who="dimas" x={300} bottom={200} h={700} pose="cheer" expr={1} delay={0} />
        {[600, 780, 950].map((x, i) => <Kid key={i} x={x} bottom={220} h={360} c={['#2a9d8f', '#f4a261', '#8ecae6'][i]} delay={i * 4} />)}
        {[0, 1, 2].map((i) => <Box key={i} x={140 + i * 120} y={1350} w={80} h={100} c="#9be3ff" r={14} style={{ opacity: 0.9 }} />)}
        {[0, 1, 2, 3, 4].map((i) => <Box key={i} x={560 + i * 80} y={1385 - (i % 2) * 24} w={90} h={70} c={i % 2 ? '#e9a23b' : '#d98a2b'} r={30} />)}
      </Frame>
      <Amount text="Rp32.000" />
    </>
  )
}
const Shot4: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame(); const p = useP(dur * 0.45)
  const wait = f > 45
  return (
    <>
      <Frame set="warung" cam={{ s: 1.9 - 0.9 * ease(p), x: 0, y: -200 * (1 - ease(p)), ox: '50%', oy: '85%' }}>
        <Char who="busri" x={230} bottom={150} h={640} expr={1} />
        <Char who="dimas" x={800} bottom={150} h={700} expr={f < 50 ? 2 : 1} />
        {['#e63946', '#f4a261', '#2a9d8f', '#fff'].map((c, i) => <Box key={i} x={390 + i * 6} y={1360 - i * 28} w={300} h={30} c={c === '#fff' ? '#f1faee' : '#f1faee'} r={15} />)}
        {['#8d3b1f', '#c9a227', '#3a7d44'].map((c, i) => <div key={i} style={{ position: 'absolute', left: 440 + i * 70, top: 1250 - i * 0, width: 60, height: 40, borderRadius: '50%', background: c, border: '4px solid #1a1212' }} />)}
      </Frame>
      <Amount text="Rp128.000" />
      {wait && <Pill top={340} size={64} bg="#ffd166" fg="#1a1212" rot={-3} delay={45}>Wait... it's only day 8!</Pill>}
    </>
  )
}
const Shot5: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame()
  const insertAt = dur - 30
  const p = interpolate(f, [0, insertAt], [0, 1], clamp)
  if (f >= insertAt) {
    return (
      <>
        <Frame set="pasar" cam={{ s: 1.25, x: interpolate(f, [insertAt, dur], [120, -120], clamp), y: -40, oy: '75%' }}>
          <Char who="joko" x={540} bottom={150} h={700} expr={3} pose="front" />
          <Box x={400} y={1000} w={290} h={150} c="#f1faee" rot={-6} style={{ fontSize: 40 }}>TEPUNG</Box>
          <Box x={130} y={1250} w={260} h={170} c="#fff" rot={4} style={{ fontSize: 40 }}>TEPUNG</Box>
          <Box x={720} y={1280} w={260} h={140} c="#ffd166" style={{ fontSize: 40 }}>TELUR</Box>
        </Frame>
        <Amount text="Rp1.024.000" />
      </>
    )
  }
  return (
    <>
      <Frame set="street" cam={{ s: 1.15 + 0.15 * ease(p), x: 20 * Math.cos(p * Math.PI), y: -40, ox: '50%', oy: '75%', r: 3 * Math.sin(p * Math.PI) }}>
        {[120, 980, 880].map((x, i) => <Kid key={i} x={x} bottom={170 + i * 6} h={330} c={['#8ecae6', '#c77dff', '#e9c46a'][i]} delay={i * 3} />)}
        <Char who="joko" x={330} bottom={160} h={650} expr={0} flip delay={2} />
        <Box x={60} y={1470} w={500} h={70} c="#3d405b" />
        {[0, 1, 2, 3].map((i) => <Box key={i} x={620 + (i % 2) * 8} y={1370 - i * 60} w={260} h={64} c="#FFD166" />)}
        <Char who="dimas" x={760} bottom={110} h={650} pose="hold" expr={1} />
      </Frame>
      <div style={{ position: 'absolute', inset: 0 }}><Rain kind="confetti" /></div>
      <Amount text="Rp1.024.000" />
    </>
  )
}
const Shot6: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame()
  const tilt = interpolate(f, [0, 55], [0, 1], { ...clamp, easing: ease })
  const swing = interpolate(f, [dur - 50, dur - 28], [0, 1], { ...clamp, easing: ease })
  return (
    <>
      <Frame set="street" cam={{ s: 1.5, x: 330 - 200 * swing, y: -550 * (1 - tilt) * -1 + 0 * swing, ox: '50%', oy: '60%', blur: swing > 0.05 && swing < 0.95 ? 10 : 0 }}>
        <div style={{ position: 'absolute', left: 130, top: 1020, width: 560, height: 400 }}>
          <Box x={0} y={90} w={560} h={190} c="#2a9d8f" />
          <Box x={-10} y={70} w={580} h={36} c="#f1faee" />
          <Box x={40} y={-60} w={480} h={110} c="#e63946" style={{ fontSize: 80, color: '#fff' }}>DIMAS</Box>
          {[100, 440].map((x) => <div key={x} style={{ position: 'absolute', left: x - 55, top: 240, width: 110, height: 110, borderRadius: '50%', background: '#222', border: '6px solid #888' }} />)}
        </div>
        <Char who="dimas" x={800} bottom={110} h={620} pose="cheer" expr={1} flip />
      </Frame>
      <Amount text="Rp8.192.000" sub="Day 14: Rp8.192.000" />
    </>
  )
}
const Shot7: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame(); const p = useP(dur)
  const cut = f > dur * 0.6
  return (
    <>
      <Frame set="warung" cam={{ s: 1 + 0.25 * ease(p), x: 0, y: 0, ox: '50%', oy: '90%' }}>
        <Box x={60} y={160} w={960} h={120} c="#e63946" style={{ fontSize: 70, color: '#fff', opacity: 0.0 }} />
        {!cut && <div style={{ position: 'absolute', left: 60, top: 1400, width: 960, height: 30, background: '#e63946', border: '5px solid #1a1212', transform: 'rotate(-1deg)' }} />}
        {cut && <>
          <div style={{ position: 'absolute', left: 60, top: 1390, width: 360, height: 30, background: '#e63946', border: '5px solid #1a1212', transform: 'rotate(-14deg)', transformOrigin: 'left' }} />
          <div style={{ position: 'absolute', left: 640, top: 1420, width: 360, height: 30, background: '#e63946', border: '5px solid #1a1212', transform: 'rotate(14deg)', transformOrigin: 'right' }} />
        </>}
        <Char who="busri" x={260} bottom={150} h={640} expr={2} />
        <Char who="dimas" x={800} bottom={150} h={700} expr={1} pose="cheer" bob={30} />
        <Box x={250} y={1020} w={580} h={90} c="#ffd166" style={{ fontSize: 46 }}>WARUNG DIMAS</Box>
      </Frame>
      <Amount text="Rp65.536.000" />
      {cut && <div style={{ position: 'absolute', inset: 0 }}><Rain kind="confetti" n={30} /></div>}
    </>
  )
}
const Shot8: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame()
  const crane = interpolate(f, [0, dur * 0.4], [0, 1], { ...clamp, easing: ease })
  const dolly = interpolate(f, [dur * 0.5, dur], [0, 1], { ...clamp, easing: Easing.in(Easing.quad) })
  return (
    <>
      <Frame set="resto" cam={{ s: 0.9 + 0.35 * crane + 0.5 * dolly, x: 0, y: -380 * (1 - crane) , ox: '50%', oy: '45%' }}>
      </Frame>
      <Char who="dimas" x={540} bottom={60} h={700} expr={f < dur * 0.6 ? 2 : 1} />
      <Amount text="Rp524.288.000" />
    </>
  )
}
const Pin: React.FC<{ x: number; y: number; d: number; label: string }> = ({ x, y, d, label }) => {
  const f = useCurrentFrame(); const { fps } = useVideoConfig()
  const s = spring({ frame: f - d, fps, config: { damping: 8 } })
  return (
    <div style={{ position: 'absolute', left: x - 30, top: y - 90, transform: `scale(${s})`, transformOrigin: 'bottom center', fontFamily: FONT, textAlign: 'center' }}>
      <div style={{ width: 60, height: 60, borderRadius: '50% 50% 50% 0', transform: 'rotate(-45deg)', background: '#e63946', border: '6px solid #1a1212', marginLeft: 0 }} />
      <div style={{ position: 'absolute', top: 66, left: -40, width: 140, fontSize: 34, fontWeight: 900, color: '#1a1212' }}>{label}</div>
    </div>
  )
}
const Shot9: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame()
  const z = interpolate(f, [10, 55], [0, 1], { ...clamp, easing: Easing.inOut(Easing.cubic) })
  const mapIn = interpolate(f, [30, 55], [0, 1], clamp)
  const blobs: [number, number, number, number, number][] = [[80, 760, 380, 150, -12], [440, 800, 150, 80, 8], [150, 940, 300, 90, 4], [520, 900, 360, 110, -4], [160, 640, 230, 100, 20]]
  return (
    <>
      <Frame set="resto" cam={{ s: 1 - 0.7 * z, x: 0, y: 200 * z, ox: '50%', oy: '50%' }} />
      <AbsoluteFill style={{ opacity: mapIn, transform: `scale(${interpolate(z, [0, 1], [2.2, 1])})`, background: '#9ad0ec' }}>
        <div style={{ position: 'absolute', left: 0, top: 250, width: 1080, height: 1100 }}>
          {blobs.map(([x, y, w, h, r], i) => <div key={i} style={{ position: 'absolute', left: x, top: y - 380 + 150, width: w * 1.4, height: h * 1.4, borderRadius: '50%', background: '#a7c957', border: '6px solid #386641', transform: `rotate(${r}deg)` }} />)}
          <Pin x={290} y={640} d={60} label="Jakarta" />
          <Pin x={450} y={700} d={72} label="Bandung" />
          <Pin x={620} y={640} d={84} label="Surabaya" />
          <Pin x={760} y={690} d={96} label="Bali" />
          <Pin x={880} y={480} d={108} label="Medan" />
        </div>
      </AbsoluteFill>
      <Amount text="Rp8.388.608.000" />
      <div style={{ position: 'absolute', left: 560, bottom: 60, width: 440, height: 640, opacity: f > 55 ? 1 : 0 }}>
        <Char who="dimas" x={220} bottom={0} h={620} expr={f < 105 ? 2 : 1} pose="hold" />
        <Box x={30} y={130} w={110} h={150} c="#222" r={20} style={{ border: '6px solid #8ecae6', fontSize: 30, color: '#9be3ff' }}>CALL</Box>
      </div>
    </>
  )
}
const Shot10: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame()
  const insertAt = dur - 30
  const p = interpolate(f, [0, insertAt], [0, 1], clamp)
  if (f >= insertAt) {
    return (
      <>
        <Frame set="pasar" cam={{ s: 1.3, x: interpolate(f, [insertAt, dur], [-100, 100], clamp), y: -30 }} />
        <Amount text="Rp67.108.864.000" />
      </>
    )
  }
  return (
    <>
      <Frame set="empire" cam={{ s: 1.5, x: 300 - 600 * p, y: 0, ox: '50%', oy: '30%' }} />
      <AbsoluteFill style={{ overflow: 'hidden' }}>
        <div style={{ position: 'absolute', inset: 0, transform: 'translateY(0)' }}>
          <Char who="joko" x={300} bottom={80} h={740} expr={2} />
          <Char who="dimas" x={800} bottom={80} h={600} expr={2} bob={4} />
        </div>
      </AbsoluteFill>
      <Box x={420} y={1180} w={260} h={80} c="#1d3557" rot={0} style={{ opacity: 0 }} />
      <Amount text="Rp67.108.864.000" />
    </>
  )
}
const countText = (f: number) => {
  const t = interpolate(f, [0, 60], [0, 1], { ...clamp, easing: Easing.in(Easing.quad) })
  return t >= 1 ? 536870912000 : 1000 * Math.pow(2, 29 * t)
}
const Shot11: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame()
  const crane = interpolate(f, [0, dur * 0.6], [0, 1], { ...clamp, easing: ease })
  const done = f >= 60
  const sky = interpolate(f, [dur * 0.6, dur], [0, 1], clamp)
  return (
    <>
      <Frame set="empire" cam={{ s: 1.2 + 0.1 * sky, x: -40 + 80 * crane, y: 450 * (1 - crane) , ox: '50%', oy: '40%' }} />
      <Char who="dimas" x={540} bottom={80} h={760} pose="cheer" expr={1} />
      <div style={{ position: 'absolute', inset: 0 }}><Rain kind="coins" n={45} /></div>
      <Pill top={150} size={done ? 96 : 96} bg="#e63946">{done ? 'Rp536.870.912.000' : fmt(countText(f))}</Pill>
      {done && <Pill top={340} size={90} bg="#ffd166" fg="#1a1212" delay={60}>≈ Rp537 MILIAR</Pill>}
    </>
  )
}
const Shot12: React.FC<{ dur: number }> = ({ dur }) => {
  const f = useCurrentFrame(); const p = useP(dur - 20)
  return (
    <>
      <Frame set="street" cam={{ s: 1.35 + 0.25 * p, x: -150 - 100 * p, y: -190 - 120 * p, ox: '50%', oy: '70%' }} bgBlur={4}>
        <Char who="dimas" x={640} bottom={0} h={1050} pose="hold" expr={3} bob={f > dur - 20 ? 0 : 3} />
      </Frame>
      <Pill top={140} size={150} bg="#e63946">Day 30?</Pill>
      <Pill bottom={170} size={60} bg="#1a1212" delay={10}>What would you buy on day 30?</Pill>
    </>
  )
}

const shotComps: React.FC<{ dur: number }>[] = [Shot1, Shot2, Shot3, Shot4, Shot5, Shot6, Shot7, Shot8, Shot9, Shot10, Shot11, Shot12]

export const Short: React.FC = () => (
  <AbsoluteFill style={{ background: '#111' }}>
    {SHOTS_T.map((t, i) => {
      const C = shotComps[i]
      return <Sequence key={i} from={t.from} durationInFrames={t.dur} name={`Shot ${i + 1}`} layout="none"><AbsoluteFill><C dur={t.dur} /></AbsoluteFill></Sequence>
    })}
    <Audio src={staticFile('final.m4a')} />
  </AbsoluteFill>
)
