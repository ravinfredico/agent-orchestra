import React from 'react'
import { CharProps, Face, FaceSpec, Hand, INK, Limb, SVG, SW } from './common'

export const JOKO_EXPRESSIONS = ['Showman grin', 'Focused', 'Thumbs-up cheer', 'Panicked']
const specs: FaceSpec[] = [
  { eye: 'open', browL: [-14, -8], browR: [-14, 8], mouth: 'grin', open: 0.2 },
  { eye: 'narrow', browL: [8, 14], browR: [8, -14], mouth: 'smile', open: 0.15, tongue: true },
  { eye: 'happy', browL: [-4, -6], browR: [-4, 6], mouth: 'grin', open: 0.4 },
  { eye: 'bulge', browL: [-14, -16], browR: [-14, 16], mouth: 'wavy', sweat: true },
]
const SKIN = '#B87333', INKH = '#111111', SHIRT = '#F4D35E', APRON = '#E76F51', PANTS = '#3D405B', TOWEL = '#90E0EF'

export const BangJoko: React.FC<CharProps> = ({ expression = 0, pose = 'front', mouthOpen, style }) => {
  const tq = pose === 'three-quarter'
  const yaw = tq ? 34 : 0
  const bx = tq ? 8 : 0
  return (
    <SVG style={style}>
      <g transform={`translate(${bx} 20)`}>
        <Limb d="M164,440 L162,545" color={PANTS} w={58} />
        <Limb d="M236,440 L238,545" color={PANTS} w={58} />
        <path d="M128,550 Q164,534 192,552 L194,578 L126,578z M208,552 Q240,534 274,550 L276,578 L206,578z" fill="#2b2b2b" stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
        {/* torso */}
        <path d="M96,290 Q200,262 304,290 L322,420 Q300,468 200,476 Q100,468 78,420Z" fill={SHIRT} stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
        <path d="M130,320 Q200,336 270,320 L296,430 Q200,470 104,430Z" fill={APRON} stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
        <rect x={160} y={400} width={80} height={36} rx={8} fill="#c9573b" stroke={INK} strokeWidth={6} />
        {/* towel */}
        <path d="M104,290 Q150,270 196,286 L180,320 L112,350Z" fill={TOWEL} stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
        {/* arms */}
        {pose === 'cheer' ? (<>
          <Limb d="M96,320 Q40,290 50,220" color={SKIN} w={46} /><Hand x={50} y={206} r={32} color={SKIN} />
          <Limb d="M304,320 Q360,290 350,220" color={SKIN} w={46} /><Hand x={350} y={206} r={32} color={SKIN} />
          <rect x={344} y={166} width={16} height={36} rx={8} fill={SKIN} stroke={INK} strokeWidth={6} />
        </>) : pose === 'hold' ? (<>
          <Limb d="M96,320 Q44,380 90,420" color={SKIN} w={46} /><Hand x={96} y={426} r={32} color={SKIN} />
          <Limb d="M304,320 Q364,330 344,260" color={SKIN} w={46} />
          <path d="M344,260 L372,150" stroke={INK} strokeWidth={22} strokeLinecap="round" /><path d="M344,260 L372,150" stroke="#C0C0C0" strokeWidth={9} strokeLinecap="round" />
          <rect x={348} y={90} width={56} height={66} rx={10} fill="#C0C0C0" stroke={INK} strokeWidth={SW} transform="rotate(10 376 120)" />
          <Hand x={344} y={262} r={32} color={SKIN} />
        </>) : (<>
          <Limb d="M96,320 Q50,390 78,450" color={SKIN} w={46} /><Hand x={80} y={460} r={32} color={SKIN} />
          <Limb d="M304,320 Q350,390 322,450" color={SKIN} w={46} /><Hand x={320} y={460} r={32} color={SKIN} />
        </>)}
        <rect x={168} y={240} width={64} height={56} fill={SKIN} stroke={INK} strokeWidth={SW} />
        {/* head */}
        <g transform={`translate(${yaw * 0.3} 0)`}>
          {/* tall chef cap */}
          <path d="M104,92 Q40,70 62,20 Q76,-22 130,-10 Q160,-44 206,-30 Q256,-48 280,-6 Q342,-14 344,34 Q352,76 296,92Z" fill="#fff" stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
          <path d="M110,70 Q200,84 292,70 L292,100 L110,100Z" fill="#fff" stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
          <ellipse cx={200} cy={166} rx={122} ry={104} fill={SKIN} stroke={INK} strokeWidth={SW} />
          <ellipse cx={tq ? 82 : 78} cy={172} rx={15} ry={25} fill={SKIN} stroke={INK} strokeWidth={SW} />
          {!tq && <ellipse cx={322} cy={172} rx={15} ry={25} fill={SKIN} stroke={INK} strokeWidth={SW} />}
          <Face cx={200} cy={168} spec={specs[expression]} yaw={yaw} mouthOpen={mouthOpen} skin={SKIN} />
          {/* moustache over mouth top */}
          <path d={`M${200 + yaw * 0.2 - 62},${216} Q${200 + yaw * 0.2 - 30},${196} ${200 + yaw * 0.2},${214} Q${200 + yaw * 0.2 + 30},${196} ${200 + yaw * 0.2 + 62},${216} Q${200 + yaw * 0.2 + 30},${232} ${200 + yaw * 0.2},${220} Q${200 + yaw * 0.2 - 30},${232} ${200 + yaw * 0.2 - 62},${216}Z`} fill={INKH} stroke={INK} strokeWidth={4} />
        </g>
      </g>
    </SVG>
  )
}
