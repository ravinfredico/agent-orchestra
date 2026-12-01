import React from 'react'
import { Ball, Box, Cyl, Ground, Moto, Scene, Stool, Sun } from './kit'

// S1 – street stall at warm dusk
export const StreetStall: React.FC = () => (
  <Scene cam={[4, 5, 17]} look={[0, 0.8, 0]} fov={60} bg="#f2a65a" fog={['#f2a65a', 18, 50]}>
    <ambientLight intensity={1.8} color="#ffd9a8" />
    <Sun p={[-10, 6, 6]} c="#ff9a4d" i={2.6} />
    <Ground c="#6b6460" />
    <Box p={[0, 0.01, -3.4]} s={[40, 0.02, 3]} c="#8a837d" />
    {/* shophouses */}
    {[-9, -4.5, 0, 4.5, 9].map((x, i) => (
      <group key={i}>
        <Box p={[x, 3 + (i % 2), -8]} s={[4.2, 6 + (i % 2) * 2, 3]} c={['#e9c46a', '#e76f51', '#8ecae6', '#c9ada7', '#a7c957'][i]} />
        <Box p={[x, 1.6, -6.45]} s={[2.4, 2.8, 0.1]} c="#3d405b" />
        <Box p={[x, 4.6 + (i % 2), -6.45]} s={[2.4, 1.2, 0.1]} c="#ffe8a3" emissive="#ffcf66" />
      </group>
    ))}
    {/* gerobak */}
    <group position={[0, 0, 0]}>
      <Box p={[0, 1.0, 0]} s={[3.4, 1.2, 1.6]} c="#2a9d8f" />
      <Box p={[0, 1.65, 0.1]} s={[3.5, 0.12, 1.8]} c="#f1faee" />
      <Box p={[0, 1.3, 0.82]} s={[3.0, 0.7, 0.05]} c="#ffd166" />
      <Cyl p={[-1.2, 0.45, 0.95]} r={0.45} h={0.15} c="#222" rot={[Math.PI / 2, 0, 0]} />
      <Cyl p={[1.2, 0.45, 0.95]} r={0.45} h={0.15} c="#222" rot={[Math.PI / 2, 0, 0]} />
      <Box p={[-1.6, 3.0, 0]} s={[0.08, 2.6, 0.08]} c="#555" /><Box p={[1.6, 3.0, 0]} s={[0.08, 2.6, 0.08]} c="#555" />
      <Box p={[0, 4.3, 0]} s={[4.2, 0.12, 2.4]} c="#e63946" r={[0.12, 0, 0]} />
      <Box p={[0, 4.12, 1.15]} s={[4.2, 0.4, 0.06]} c="#fff" />
      {[-1.2, -0.4, 0.4, 1.2].map((x, i) => <Ball key={i} p={[x, 2.0, 0.1]} r={0.28} c={['#f4a261', '#e9c46a', '#e76f51', '#f4a261'][i]} />)}
      <Box p={[0, 2.7, 0.2]} s={[1, 0.5, 0.05]} c="#fff" />
    </group>
    {/* stools + table */}
    <Stool p={[-3.4, 0, 2.2]} /><Stool p={[-4.4, 0, 3.4]} c="#2a9d8f" /><Stool p={[-2.4, 0, 3.4]} c="#f4a261" />
    <Box p={[-3.4, 0.9, 3.0]} s={[1.6, 0.1, 1.0]} c="#f1faee" />
    {[[-4.1, 2.7], [-2.7, 2.7], [-4.1, 3.3], [-2.7, 3.3]].map(([x, z], i) => <Cyl key={i} p={[x, 0.45, z]} r={0.05} h={0.9} c="#666" />)}
    {[-3.8, -3.4, -3.0].map((x, i) => <Cyl key={i} p={[x, 1.1, 3]} r={0.14} h={0.3} c="#9be3ff" />)}
    <Moto p={[4.2, 0, 1.5]} c="#e63946" ry={0.4} /><Moto p={[6, 0, -0.5]} c="#264653" ry={-0.2} /><Moto p={[-6.5, 0, 0.5]} c="#f4d35e" ry={0.1} />
    {/* lamp posts */}
    {[-6, 7].map((x, i) => <group key={i}><Cyl p={[x, 2.5, -2.4]} r={0.08} h={5} c="#444" /><Ball p={[x, 5.1, -2.4]} r={0.3} c="#fff3b0" emissive="#ffd666" /></group>)}
    <Ball p={[-14, 6, -20]} r={3} c="#ffe2a0" emissive="#ffc766" />
  </Scene>
)
