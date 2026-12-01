import React from 'react'
import { Ball, Box, Cyl, Ground, Lantern, Scene, Sign, Sun } from './kit'

// S4 – bright 2-floor restaurant, lanterns, queue
const Person: React.FC<{ p: [number, number, number]; c: string }> = ({ p, c }) => (
  <group position={p}>
    <Cyl p={[0, 0.55, 0]} r={0.28} h={1.1} c={c} />
    <Ball p={[0, 1.35, 0]} r={0.28} c="#c68642" />
    <Ball p={[0, 1.5, -0.03]} r={0.27} c="#1b1b1b" />
  </group>
)
export const Restaurant: React.FC = () => (
  <Scene cam={[1, 5, 24]} look={[0, 2.4, 0]} fov={58} bg="#9fd3f5" fog={['#bfe3f7', 30, 80]}>
    <ambientLight intensity={1.2} />
    <Sun p={[8, 14, 12]} i={1.8} />
    <Ground c="#8f8f95" />
    <Box p={[0, 0.05, 6]} s={[40, 0.1, 5]} c="#b9b9bf" />
    {/* building */}
    <Box p={[0, 3.5, -1]} s={[12, 7, 4]} c="#f6efe0" />
    <Box p={[0, 7.2, -1]} s={[12.6, 0.5, 4.6]} c="#9c1c1c" />
    <Box p={[0, 3.6, 1.1]} s={[12.6, 0.4, 1.4]} c="#b22222" />
    <Box p={[0, 8.0, -1]} s={[10, 1.4, 3.6]} c="#9c1c1c" />
    <Sign p={[0, 6.4, 1.4]} w={8} h={1.1} text="RESTORAN DIMAS" bg="#7a1010" fg="#ffe28a" glow />
    {/* windows floor 1 & 2 */}
    {[-4, -2, 2, 4].map((x, i) => <Box key={i} p={[x, 1.8, 1.05]} s={[1.3, 1.6, 0.1]} c="#ffe8a3" emissive="#ffcf66" ei={0.7} />)}
    {[-4, -2, 0, 2, 4].map((x, i) => <Box key={i} p={[x, 5.3, 1.05]} s={[1.3, 1.6, 0.1]} c="#ffe8a3" emissive="#ffcf66" ei={0.7} />)}
    <Box p={[0, 1.5, 1.05]} s={[1.8, 2.8, 0.12]} c="#6d2b1a" />
    {/* balcony */}
    <Box p={[0, 4.0, 1.9]} s={[12, 0.15, 1.6]} c="#7a4a2a" />
    {Array.from({ length: 16 }).map((_, i) => <Box key={i} p={[-5.6 + i * 0.75, 4.5, 2.65]} s={[0.08, 0.9, 0.08]} c="#7a4a2a" />)}
    {/* lanterns */}
    {Array.from({ length: 9 }).map((_, i) => <Lantern key={i} p={[-6 + i * 1.5, 3.4, 3.0]} s={0.9} />)}
    {Array.from({ length: 7 }).map((_, i) => <Lantern key={i} p={[-4.5 + i * 1.5, 7.9 - 5.2 + 5.2, 2.6]} s={0.8} />)}
    {/* queue */}
    {Array.from({ length: 10 }).map((_, i) => <Person key={i} p={[1 + i * 1.1, 0, 4.6 + (i % 2) * 0.4]} c={['#e63946', '#2a9d8f', '#f4d35e', '#6a4c93', '#264653'][i % 5]} />)}
    {Array.from({ length: 6 }).map((_, i) => <Person key={i} p={[-1 - i * 1.0, 0, 5.4 - i * 0.4]} c={['#f4a261', '#8ecae6', '#e76f51'][i % 3]} />)}
    {/* side buildings */}
    <Box p={[-12, 4, -2]} s={[7, 8, 4]} c="#d6c6b0" /><Box p={[13, 5, -2]} s={[8, 10, 4]} c="#c7d3dc" />
  </Scene>
)
