import React from 'react'
import { CharProps, Face, FaceSpec, Hand, INK, Limb, SVG, SW } from './common'

export const BUSRI_EXPRESSIONS = ['Warm smile', 'Proud', 'Teary happy', 'Stern scold']
const specs: FaceSpec[] = [
  { eye: 'happy', browL: [0, 4], browR: [0, -4], mouth: 'smile', cheeks: true },
  { eye: 'closed', browL: [-8, -6], browR: [-8, 6], mouth: 'smile', open: 0.2 },
  { eye: 'tear', browL: [-2, -14], browR: [-2, 14], mouth: 'wobble' },
  { eye: 'narrow', browL: [10, 18], browR: [10, -18], mouth: 'frown', blush: false },
]
const SKIN = '#A9713C', HAIR = '#4A4A4A', BLOUSE = '#2A9D8F', SKIRT = '#6D4C41', APRON = '#F1FAEE', SANDAL = '#8D99AE', GOLD = '#E9C46A'

export const BuSri: React.FC<CharProps> = ({ expression = 0, pose = 'front', mouthOpen, style }) => {
  const tq = pose === 'three-quarter'
  const yaw = tq ? 34 : 0
  const bx = tq ? 10 : 0
  return (
    <SVG style={style}>
      <g transform={`translate(${bx} 40)`}>
        {/* skirt */}
        <path d="M110,360 Q200,350 290,360 L328,530 Q200,552 72,530Z" fill={SKIRT} stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
        {[[130, 430], [200, 470], [270, 430], [160, 500], [240, 505], [100, 495], [300, 495]].map(([x, y], i) => (
          <path key={i} d={`M${x},${y - 10} l10,10 -10,10 -10,-10z`} fill={GOLD} />
        ))}
        <path d="M150,538 h40 v16 h-40z M210,538 h40 v16 h-40z" fill={SKIN} stroke={INK} strokeWidth={SW} />
        <path d="M134,560 Q170,544 196,560 L198,578 L132,578z M204,560 Q240,544 266,560 L268,578 L202,578z" fill={SANDAL} stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
        {/* blouse torso */}
        <path d="M108,290 Q200,262 292,290 L312,375 Q200,395 88,375Z" fill={BLOUSE} stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
        {/* apron */}
        <path d="M146,300 Q200,318 254,300 L282,470 Q200,490 118,470Z" fill={APRON} stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
        <path d="M170,400 q14,-18 30,-4 q14,10 6,26 q-22,8 -36,-22z" fill="#d6402b" opacity={0.85} />
        {/* arms */}
        {pose === 'cheer' ? (<>
          <Limb d="M110,310 Q56,270 64,210" color={SKIN} w={34} /><Hand x={64} y={200} r={26} color={SKIN} />
          <Limb d="M290,310 Q344,270 336,210" color={SKIN} w={34} /><Hand x={336} y={200} r={26} color={SKIN} />
        </>) : pose === 'hold' ? (<>
          {/* ladle pointed + plate */}
          <Limb d="M292,320 Q350,330 340,262" color={SKIN} w={34} />
          <path d="M340,256 L392,150" stroke={INK} strokeWidth={22} strokeLinecap="round" /><path d="M340,256 L392,150" stroke="#B0B0B0" strokeWidth={9} strokeLinecap="round" />
          <ellipse cx={398} cy={132} rx={30} ry={22} fill="#B0B0B0" stroke={INK} strokeWidth={SW} />
          <Hand x={340} y={262} r={26} color={SKIN} />
          <Limb d="M108,320 Q70,380 100,410" color={SKIN} w={34} />
          <ellipse cx={104} cy={412} rx={52} ry={14} fill="#fff" stroke={INK} strokeWidth={SW} />
          <ellipse cx={104} cy={402} rx={34} ry={14} fill="#f6f0d8" stroke={INK} strokeWidth={5} /><circle cx={96} cy={398} r={9} fill="#c8432b" /><circle cx={116} cy={402} r={7} fill="#6aa84f" />
          <Hand x={92} y={420} r={22} color={SKIN} />
        </>) : (<>
          <Limb d="M108,320 Q64,350 112,400" color={SKIN} w={34} /><Hand x={120} y={402} r={26} color={SKIN} />
          <Limb d="M292,320 Q336,350 288,400" color={SKIN} w={34} /><Hand x={280} y={402} r={26} color={SKIN} />
        </>)}
        <path d="M180,262 L180,296 Q200,310 220,296 L220,262Z" fill={SKIN} stroke={INK} strokeWidth={SW} />
        {/* head */}
        <g transform={`translate(${yaw * 0.3} 0)`}>
          <circle cx={200} cy={32} r={44} fill={HAIR} stroke={INK} strokeWidth={SW} />
          <path d="M172,26 q28,-18 56,0" stroke="#bdbdbd" strokeWidth={6} fill="none" strokeLinecap="round" />
          <ellipse cx={200} cy={150} rx={128} ry={112} fill={SKIN} stroke={INK} strokeWidth={SW} />
          <ellipse cx={tq ? 78 : 74} cy={160} rx={14} ry={24} fill={SKIN} stroke={INK} strokeWidth={SW} />
          {!tq && <ellipse cx={326} cy={160} rx={14} ry={24} fill={SKIN} stroke={INK} strokeWidth={SW} />}
          <path d="M74,138 Q82,50 200,42 Q318,50 326,138 Q300,92 250,84 Q200,76 150,84 Q100,92 74,138Z" fill={HAIR} stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
          <path d="M120,88 Q140,70 168,66 M240,66 Q268,70 286,86" stroke="#bdbdbd" strokeWidth={6} fill="none" strokeLinecap="round" />
          <Face cx={200} cy={158} spec={specs[expression]} yaw={yaw} mouthOpen={mouthOpen} skin={SKIN} brow="#2d2d2d" />
        </g>
      </g>
    </SVG>
  )
}
