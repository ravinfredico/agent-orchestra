import React from 'react'
import { CharProps, Face, FaceSpec, Hand, INK, Limb, SVG, SW } from './common'

export const DIMAS_EXPRESSIONS = ['Curious', 'Delighted', 'Shocked', 'Smug wink']
const specs: FaceSpec[] = [
  { eye: 'open', browL: [0, 0], browR: [-14, -12], mouth: 'smile', tilt: -6 },
  { eye: 'wide', browL: [-8, -8], browR: [-8, 8], mouth: 'grin', open: 0.5, sparkle: true, tongue: true },
  { eye: 'wide', browL: [-14, -14], browR: [-14, 14], mouth: 'o', open: 0.8, sweat: true },
  { eye: 'wink', browL: [2, 8], browR: [2, -8], mouth: 'smirk' },
]
const SKIN = '#C68642', HAIR = '#1B1B1B', SHIRT = '#E63946', JEANS = '#264653', SANDAL = '#F4A261', PACK = '#2A9D8F'

export const Dimas: React.FC<CharProps> = ({ expression = 0, pose = 'front', mouthOpen, style }) => {
  const tq = pose === 'three-quarter'
  const yaw = tq ? 34 : 0
  const bx = tq ? 14 : 0
  const cheer = pose === 'cheer'
  const hold = pose === 'hold'
  return (
    <SVG style={style}>
      <g transform={`translate(${bx} 0)`}>
        {/* backpack (behind) */}
        <rect x={tq ? 98 : 112} y={250} width={tq ? 120 : 176} height={170} rx={40} fill={PACK} stroke={INK} strokeWidth={SW} transform={tq ? 'translate(-50 0)' : ''} />
        <rect x={tq ? 66 : 88} y={290} width={50} height={90} rx={20} fill="#21867a" stroke={INK} strokeWidth={SW} transform={tq ? '' : 'translate(-6 0)'} />
        {/* legs */}
        <Limb d="M172,430 L168,540" color={JEANS} w={44} />
        <Limb d="M228,430 L232,540" color={JEANS} w={44} />
        <path d="M148,540 h44 v14 h-44z M208,540 h44 v14 h-44z" fill="#e9d8b8" stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
        <path d="M138,562 Q172,548 202,562 L204,580 L136,580z M198,562 Q232,548 262,562 L264,580 L196,580z" fill={SANDAL} stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
        {/* arms */}
        {cheer ? (<>
          <Limb d="M150,285 Q90,230 96,150" color={SKIN} w={28} /><Hand x={96} y={140} color={SKIN} />
          <Limb d="M250,285 Q310,230 304,150" color={SKIN} w={28} /><Hand x={304} y={140} color={SKIN} />
        </>) : hold ? (<>
          <Limb d="M150,290 Q100,360 120,440" color={SKIN} w={28} /><Hand x={120} y={450} color={SKIN} />
          <Limb d="M250,290 Q320,260 300,200" color={SKIN} w={28} /><Hand x={300} y={196} color={SKIN} />
          <g transform="rotate(-12 306 160)"><rect x={268} y={132} width={78} height={44} rx={5} fill="#8FB8A8" stroke={INK} strokeWidth={SW - 2} /><path d="M282,146 q12,-8 24,0 t24,0 M282,164 h50" stroke="#7a8782" strokeWidth={5} fill="none" /></g>
          <Hand x={300} y={190} r={20} color={SKIN} />
        </>) : (<>
          <Limb d="M150,290 Q108,370 122,460" color={SKIN} w={28} /><Hand x={122} y={470} color={SKIN} />
          <Limb d="M250,290 Q292,370 278,460" color={SKIN} w={28} /><Hand x={278} y={470} color={SKIN} />
        </>)}
        {/* torso */}
        <path d="M148,270 Q200,250 252,270 L262,430 Q200,448 138,430Z" fill={SHIRT} stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
        <rect x={tq ? 196 : 206} y={330} width={40} height={30} rx={6} fill="#fff" stroke={INK} strokeWidth={6} />
        <text x={tq ? 216 : 226} y={353} fontSize={22} fontWeight={900} textAnchor="middle" fill={INK} fontFamily="Arial, sans-serif">Rp</text>
        {/* neck */}
        <rect x={180} y={235} width={40} height={36} fill={SKIN} stroke={INK} strokeWidth={SW} />
        {/* straps */}
        <path d="M168,262 L158,400 M232,262 L242,400" stroke="#1d7a6f" strokeWidth={12} strokeLinecap="round" fill="none" />
        {/* head */}
        <g transform={`translate(${yaw * 0.3} 0)`}>
          <path d="M96,100 L112,30 L146,76 L176,6 L204,64 L240,14 L252,78 L292,44 L304,110 Z" fill={HAIR} stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
          <ellipse cx={200} cy={150} rx={118} ry={106} fill={SKIN} stroke={INK} strokeWidth={SW} />
          <ellipse cx={tq ? 86 : 82} cy={160} rx={16} ry={26} fill={SKIN} stroke={INK} strokeWidth={SW} />
          {!tq && <ellipse cx={318} cy={160} rx={16} ry={26} fill={SKIN} stroke={INK} strokeWidth={SW} />}
          <path d="M88,120 Q110,50 200,56 Q290,50 312,120 Q290,86 250,92 L240,64 L214,96 L190,70 L160,98 L136,76 L128,100 Q104,96 88,120Z" fill={HAIR} stroke={INK} strokeWidth={SW} strokeLinejoin="round" />
          <Face cx={200} cy={158} spec={specs[expression]} yaw={yaw} mouthOpen={mouthOpen} skin={SKIN} />
        </g>
      </g>
    </SVG>
  )
}
