import React from 'react'
import { Ball, Box, Cyl, Ground, Scene, Sign, Stool, Sun } from './kit'

// S2 – Warung Bu Sri
export const WarungBuSri: React.FC = () => (
  <Scene cam={[2, 3.5, 17]} look={[0, 1.2, 0]} fov={58} bg="#ffe9c7">
    <ambientLight intensity={1.1} />
    <Sun p={[6, 10, 10]} i={1.8} c="#fff1d6" />
    <Ground c="#b9a48a" />
    {/* shell */}
    <Box p={[0, 3, -2.2]} s={[10, 6, 0.4]} c="#f6e7c1" />
    <Box p={[-5, 3, 0]} s={[0.4, 6, 4.6]} c="#e8d29b" /><Box p={[5, 3, 0]} s={[0.4, 6, 4.6]} c="#e8d29b" />
    <Box p={[0, 6.1, 0.2]} s={[10.6, 0.4, 5.2]} c="#8d5524" r={[0.1, 0, 0]} />
    <Box p={[0, 5.2, 2.55]} s={[10, 1.2, 0.2]} c="#2a9d8f" />
    <Sign p={[0, 5.2, 2.7]} w={7} h={1.0} text="WARUNG BU SRI" bg="#2a9d8f" fg="#fff3b0" />
    {/* counter + glass display */}
    <Box p={[-1.5, 0.9, 1.2]} s={[6, 1.8, 1.4]} c="#8d5524" />
    <Box p={[-1.5, 2.5, 1.2]} s={[5.8, 1.5, 1.3]} c="#bfeaf5" />
    <Box p={[-1.5, 1.85, 1.2]} s={[5.9, 0.08, 1.4]} c="#fff" />
    {[-3.5, -2.6, -1.7, -0.8, 0.1].map((x, i) => <Cyl key={i} p={[x, 2.2, 1.2]} r={0.32} h={0.35} c="#fff" />)}
    {[-3.5, -2.6, -1.7, -0.8, 0.1].map((x, i) => <Ball key={i} p={[x, 2.45, 1.2]} r={0.24} c={['#c8432b', '#6aa84f', '#e9a23b', '#8b3a1f', '#f4d35e'][i]} />)}
    {[-3.8, -2.8, -1.8].map((x, i) => <Box key={i} p={[x, 3.0, 1.2]} s={[0.7, 0.4, 0.5]} c="#e9a23b" />)}
    {[-0.8, 0, 0.8].map((x, i) => <Ball key={i} p={[x, 2.95, 1.2]} r={0.25} c="#d98e2a" />)}
    {/* es teh dispenser */}
    <Box p={[2.5, 2.0, 1.2]} s={[1, 1, 1]} c="#fff" />
    <Cyl p={[2.5, 3.1, 1.2]} r={0.45} h={1.2} c="#f4a261" />
    <Box p={[2.5, 1.6, 1.75]} s={[0.2, 0.3, 0.2]} c="#aaa" />
    <Box p={[2.5, 0.9, 1.2]} s={[1.8, 1.8, 1.4]} c="#6d4c41" />
    {/* shelves back wall */}
    <Box p={[0, 3.4, -1.9]} s={[8, 0.1, 0.6]} c="#8d5524" /><Box p={[0, 4.4, -1.9]} s={[8, 0.1, 0.6]} c="#8d5524" />
    {Array.from({ length: 12 }).map((_, i) => <Cyl key={i} p={[-3.6 + i * 0.65, i % 2 ? 3.7 : 4.7, -1.9]} r={0.18} h={0.5} c={['#e63946', '#2a9d8f', '#f4d35e'][i % 3]} />)}
    {/* hanging bulbs + table */}
    {[-3, 0, 3].map((x, i) => <Ball key={i} p={[x, 5, 2.2]} r={0.2} c="#fff3b0" emissive="#ffd666" />)}
    <Box p={[-3, 0.9, 4.4]} s={[2.4, 0.1, 1.4]} c="#d62828" /><Stool p={[-4.6, 0, 4.4]} c="#2a9d8f" /><Stool p={[-1.4, 0, 4.4]} c="#2a9d8f" />
    {[-3.8, -2.2].map((x, i) => <Cyl key={i} p={[x, 0.45, 4.4]} r={0.06} h={0.9} c="#555" />)}
    <Cyl p={[-3.4, 1.0, 4.4]} r={0.4} h={0.08} c="#fff" /><Cyl p={[-2.4, 1.0, 4.4]} r={0.4} h={0.08} c="#fff" />
  </Scene>
)
