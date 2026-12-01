import React from 'react'
import { AbsoluteFill } from 'remotion'
import { Dimas, DIMAS_EXPRESSIONS } from './chars/Dimas'
import { BuSri, BUSRI_EXPRESSIONS } from './chars/BuSri'
import { BangJoko, JOKO_EXPRESSIONS } from './chars/BangJoko'
import type { CharProps } from './chars/common'

const defs: Record<string, { C: React.FC<CharProps>; names: string[]; title: string; bg: string }> = {
  dimas: { C: Dimas, names: DIMAS_EXPRESSIONS, title: 'DIMAS', bg: '#fdebd0' },
  busri: { C: BuSri, names: BUSRI_EXPRESSIONS, title: 'BU SRI', bg: '#d5f0ea' },
  joko: { C: BangJoko, names: JOKO_EXPRESSIONS, title: 'BANG JOKO', bg: '#fff3c4' },
}
export const CharacterSheet: React.FC<{ who: string }> = ({ who }) => {
  const { C, names, title, bg } = defs[who]
  const cells: { label: string; props: CharProps }[] = [
    { label: 'Front', props: { pose: 'front', expression: 0 } },
    { label: 'Three-quarter', props: { pose: 'three-quarter', expression: 0 } },
    ...names.map((n, i) => ({ label: `${i + 1}. ${n}`, props: { pose: 'front' as const, expression: i } })),
  ]
  return (
    <AbsoluteFill style={{ background: bg, fontFamily: 'Arial, sans-serif' }}>
      <div style={{ position: 'absolute', left: 40, top: 14, fontSize: 54, fontWeight: 900, color: '#1a1212' }}>{title} – character sheet</div>
      <div style={{ position: 'absolute', top: 90, left: 0, right: 0, bottom: 0, display: 'grid', gridTemplateColumns: '1fr 1fr 1fr', gridTemplateRows: "555px 555px" }}>
        {cells.map((c, i) => (
          <div key={i} style={{ position: 'relative', borderRight: '2px dashed #0002', borderTop: '2px dashed #0002', padding: "8px 0 40px", height: 555, boxSizing: "border-box", overflow: "hidden" }}>
            <div style={{ height: '100%' }}><C {...c.props} /></div>
            <div style={{ position: 'absolute', bottom: 6, width: '100%', textAlign: 'center', fontSize: 30, fontWeight: 700 }}>{c.label}</div>
          </div>
        ))}
      </div>
    </AbsoluteFill>
  )
}
