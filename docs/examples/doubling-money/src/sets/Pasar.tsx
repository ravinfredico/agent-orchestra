import React from 'react'
import { Ball, Box, Cyl, Ground, Scene, Sun } from './kit'

// S3 – busy morning market
const Stall: React.FC<{ x: number; z: number; tarp: string; goods: string }> = ({ x, z, tarp, goods }) => (
  <group position={[x, 0, z]}>
    {[-1.6, 1.6].map((dx, i) => <Cyl key={i} p={[dx, 1.6, -1]} r={0.06} h={3.2} c="#7a5230" />)}
    {[-1.6, 1.6].map((dx, i) => <Cyl key={i} p={[dx, 1.3, 1]} r={0.06} h={2.6} c="#7a5230" />)}
    <Box p={[0, 3.1, 0]} s={[3.8, 0.1, 2.9]} c={tarp} r={[0.18, 0, 0]} />
    <Box p={[0, 0.5, 0.2]} s={[3.2, 1.0, 1.2]} c="#a8794a" />
    {[-1.2, -0.4, 0.4, 1.2].map((dx, i) => <Ball key={i} p={[dx, 1.15, 0.2]} r={0.32} c={goods} />)}
  </group>
)
export const Pasar: React.FC = () => (
  <Scene cam={[0, 5, 18]} look={[0, 0.6, -2]} fov={62} bg="#cfe8f7" fog={['#cfe8f7', 20, 60]}>
    <ambientLight intensity={1.1} />
    <Sun p={[8, 12, 8]} c="#fff6e0" i={2} />
    <Ground c="#9b8b78" />
    <Stall x={-5} z={-3} tarp="#e63946" goods="#d62828" /><Stall x={0} z={-3} tarp="#2a7de1" goods="#ffd166" />
    <Stall x={5} z={-3} tarp="#f4a261" goods="#6aa84f" /><Stall x={-3} z={-9} tarp="#2a9d8f" goods="#fff" /><Stall x={4} z={-9} tarp="#9b5de5" goods="#e9c46a" />
    {/* chili crates & flour sacks foreground */}
    {[[-3.5, 3], [-2.3, 3], [-2.9, 3.0]].map(([x, z], i) => <group key={i}><Box p={[x, i === 2 ? 1.2 : 0.4, z]} s={[1.1, 0.8, 1.1]} c="#b5803f" /><Box p={[x, i === 2 ? 1.65 : 0.85, z]} s={[1, 0.15, 1]} c="#d62828" /></group>)}
    {[[2, 3.2], [3.3, 3.4], [2.6, 3.3]].map(([x, z], i) => <Box key={i} p={[x, i === 2 ? 1.5 : 0.5, z]} s={[1.1, i === 2 ? 0.9 : 1, 0.8]} c="#f7f1e3" r={[0, 0.2 * i, 0]} />)}
    {[[-5.5, 4], [5.8, 2]].map(([x, z], i) => <Box key={i} p={[x, 0.4, z]} s={[1.1, 0.8, 1.1]} c="#b5803f" />)}
    {/* hanging tarps overhead */}
    <Box p={[0, 6.6, 0]} s={[18, 0.1, 5]} c="#ffd166" r={[0.1, 0, 0]} />
    <Box p={[-8, 5.5, -6]} s={[5, 0.1, 6]} c="#e63946" r={[0, 0, 0.2]} />
    {/* background buildings */}
    <Box p={[0, 5, -16]} s={[34, 10, 1]} c="#d9c3a5" />
  </Scene>
)
