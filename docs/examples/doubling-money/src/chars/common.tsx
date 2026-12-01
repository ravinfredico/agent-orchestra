import React from 'react'
export const INK = '#1a1212'
export const SW = 9
export type Pose = 'front' | 'three-quarter' | 'cheer' | 'hold'
export type CharProps = { expression?: number; pose?: Pose; mouthOpen?: number; style?: React.CSSProperties }

export type FaceSpec = {
  eye: 'open' | 'wide' | 'half' | 'closed' | 'happy' | 'wink' | 'bulge' | 'tear' | 'narrow'
  browL: [number, number]; browR: [number, number] // [dy, rotation deg]
  mouth: 'smile' | 'grin' | 'o' | 'smirk' | 'flat' | 'wavy' | 'wobble' | 'frown'
  open?: number
  sweat?: boolean; sparkle?: boolean; blush?: boolean; tongue?: boolean; tilt?: number; cheeks?: boolean
}

export const Limb: React.FC<{ d: string; color: string; w: number }> = ({ d, color, w }) => (
  <g fill="none" strokeLinecap="round" strokeLinejoin="round">
    <path d={d} stroke={INK} strokeWidth={w + SW * 2} />
    <path d={d} stroke={color} strokeWidth={w} />
  </g>
)
export const Hand: React.FC<{ x: number; y: number; r?: number; color: string }> = ({ x, y, r = 24, color }) => (
  <circle cx={x} cy={y} r={r} fill={color} stroke={INK} strokeWidth={SW} />
)

const Eye: React.FC<{ x: number; y: number; spec: FaceSpec; side: 'L' | 'R'; yaw: number }> = ({ x, y, spec, side, yaw }) => {
  const k = spec.eye
  const sq = side === (yaw > 0 ? 'L' : 'R') && yaw !== 0 ? 0.82 : 1
  const px = yaw * 0.35
  const lid = { stroke: INK, strokeWidth: SW, fill: 'none', strokeLinecap: 'round' as const }
  if (k === 'closed') return <path d={`M${x - 24 * sq},${y} Q${x},${y + 6} ${x + 24 * sq},${y}`} {...lid} />
  if (k === 'happy') return <path d={`M${x - 26 * sq},${y + 8} Q${x},${y - 26} ${x + 26 * sq},${y + 8}`} {...lid} />
  if (k === 'wink' && side === 'R') return <path d={`M${x - 24 * sq},${y + 4} Q${x},${y - 18} ${x + 24 * sq},${y + 4}`} {...lid} />
  const rx = (k === 'wide' || k === 'bulge' ? 33 : 28) * sq
  const ry = k === 'wide' ? 36 : k === 'bulge' ? 40 : k === 'narrow' ? 18 : k === 'half' || k === 'wink' ? 28 : 31
  const pr = k === 'bulge' ? 7 : k === 'wide' ? 12 : 14
  return (
    <g>
      <ellipse cx={x} cy={y} rx={rx} ry={ry} fill="#fff" stroke={INK} strokeWidth={SW} />
      <circle cx={x + px} cy={y + (k === 'tear' ? 4 : 0)} r={pr} fill={INK} />
      <circle cx={x + px - 5} cy={y - 6} r={4.5} fill="#fff" />
      {(k === 'half' || k === 'wink') && <path d={`M${x - rx - 4},${y - ry + 14} Q${x},${y - ry - 2} ${x + rx + 4},${y - ry + 14} L${x + rx + 4},${y - ry - 6} L${x - rx - 4},${y - ry - 6}Z`} fill="var(--skin)" stroke={INK} strokeWidth={SW - 2} />}
      {k === 'tear' && <ellipse cx={x} cy={y + ry - 6} rx={rx - 6} ry={7} fill="#9be3ff" opacity={0.85} />}
    </g>
  )
}

export const Face: React.FC<{ cx: number; cy: number; spec: FaceSpec; yaw?: number; mouthOpen?: number; skin: string; brow?: string; noseColor?: string }> = ({
  cx, cy, spec, yaw = 0, mouthOpen, skin, brow = INK,
}) => {
  const ex = 50
  const open = mouthOpen ?? spec.open ?? 0
  const fx = cx + yaw
  const mx = fx + yaw * 0.2
  const my = cy + 62
  let mouth: React.ReactNode
  const dark = '#5a1620'
  const line = { stroke: INK, strokeWidth: SW, fill: 'none', strokeLinecap: 'round' as const, strokeLinejoin: 'round' as const }
  switch (spec.mouth) {
    case 'grin':
    case 'smile': {
      const w = spec.mouth === 'grin' ? 48 : 34
      const h = 8 + open * 70 + (spec.mouth === 'grin' ? 24 : 0)
      mouth = open > 0.05 || spec.mouth === 'grin' ? (
        <g>
          <path d={`M${mx - w},${my - 8} Q${mx},${my - 2} ${mx + w},${my - 8} Q${mx + w - 6},${my + h} ${mx},${my + h} Q${mx - w + 6},${my + h} ${mx - w},${my - 8}Z`} fill={dark} stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
          <path d={`M${mx - w + 6},${my - 6} Q${mx},${my} ${mx + w - 6},${my - 6} L${mx + w - 8},${my + 8} Q${mx},${my + 14} ${mx - w + 8},${my + 8}Z`} fill="#fff" />
          {spec.tongue && <ellipse cx={mx} cy={my + h - 8} rx={16} ry={8} fill="#e86a7a" />}
        </g>
      ) : <path d={`M${mx - w},${my - 6} Q${mx},${my + 26} ${mx + w},${my - 6}`} {...line} />
      break
    }
    case 'o':
      mouth = <ellipse cx={mx} cy={my + 12} rx={22 + open * 12} ry={20 + open * 44} fill={dark} stroke={INK} strokeWidth={SW} />
      break
    case 'smirk':
      mouth = <path d={`M${mx - 30},${my + 4} Q${mx + 6},${my + 14} ${mx + 40},${my - 14}`} {...line} />
      break
    case 'flat':
      mouth = <path d={`M${mx - 30},${my + 6} L${mx + 30},${my + 6}`} {...line} />
      break
    case 'frown':
      mouth = <path d={`M${mx - 30},${my + 16} Q${mx},${my - 8} ${mx + 30},${my + 16}`} {...line} />
      break
    case 'wavy':
      mouth = <path d={`M${mx - 38},${my + 6} q10,-16 19,0 t19,0 t19,0 t19,0`} {...line} />
      break
    case 'wobble':
      mouth = <path d={`M${mx - 32},${my + 4} q8,12 16,0 t16,0 t16,0 t16,0`} {...line} />
      break
  }
  const brows = (['L', 'R'] as const).map((s) => {
    const [dy, rot] = s === 'L' ? spec.browL : spec.browR
    const bx = s === 'L' ? fx - ex : fx + ex
    const sq = (yaw > 0 && s === 'L') || (yaw < 0 && s === 'R') ? 0.8 : 1
    return <path key={s} d={`M${bx - 30 * sq},${cy - 50 + dy} L${bx + 30 * sq},${cy - 50 + dy}`} stroke={brow} strokeWidth={14} strokeLinecap="round" transform={`rotate(${s === 'L' ? rot : -rot} ${bx} ${cy - 50 + dy})`} />
  })
  return (
    <g style={{ ['--skin' as string]: skin }} transform={spec.tilt ? `rotate(${spec.tilt} ${cx} ${cy})` : undefined}>
      {spec.blush !== false && <><ellipse cx={fx - 84} cy={cy + 38} rx={20} ry={11} fill="#e8505b" opacity={0.35} /><ellipse cx={fx + 84 - yaw * 1.1} cy={cy + 38} rx={20} ry={11} fill="#e8505b" opacity={0.35} /></>}
      <Eye x={fx - ex} y={cy} spec={spec} side="L" yaw={yaw} />
      <Eye x={fx + ex} y={cy} spec={spec} side="R" yaw={yaw} />
      {brows}
      <path d={`M${fx + yaw * 0.3 - 8},${cy + 30} Q${fx + yaw * 0.3},${cy + 40} ${fx + yaw * 0.3 + 10},${cy + 30}`} {...line} strokeWidth={6} opacity={0.6} />
      {mouth}
      {spec.sparkle && <><path d={`M${fx - ex + 12},${cy - 12} l4,-10 4,10 10,4 -10,4 -4,10 -4,-10 -10,-4z`} fill="#fff" /><path d={`M${fx + ex + 12},${cy - 12} l4,-10 4,10 10,4 -10,4 -4,10 -4,-10 -10,-4z`} fill="#fff" /></>}
      {spec.sweat && <path d={`M${fx + 112},${cy - 70} q-20,34 0,44 q20,-10 0,-44z`} fill="#9be3ff" stroke={INK} strokeWidth={6} />}
    </g>
  )
}

export const SVG: React.FC<{ children: React.ReactNode; style?: React.CSSProperties }> = ({ children, style }) => (
  <svg viewBox="0 -60 400 680" style={{ width: '100%', height: '100%', overflow: 'visible', ...style }}>{children}</svg>
)
