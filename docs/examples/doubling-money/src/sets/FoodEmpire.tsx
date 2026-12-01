import React from 'react'
import { Box, Cyl, Ground, Scene, Sign, Sun, Ball } from './kit'

// S5 – mega food empire at night: neon skyline, factories, trucks, rooftop
const Tower: React.FC<{ p: [number, number, number]; h: number; w?: number; c: string }> = ({ p, h, w = 3, c }) => (
  <group position={p}>
    <Box p={[0, h / 2, 0]} s={[w, h, w]} c={c} />
    {Array.from({ length: Math.floor(h / 1.4) }).map((_, i) => <Box key={i} p={[0, 0.9 + i * 1.4, w / 2 + 0.03]} s={[w * 0.8, 0.5, 0.05]} c="#ffe28a" emissive="#ffc94d" ei={0.9} />)}
  </group>
)
const Truck: React.FC<{ p: [number, number, number] }> = ({ p }) => (
  <group position={p}>
    <Box p={[0, 1.2, 0]} s={[4, 2, 1.8]} c="#f1faee" /><Box p={[2.5, 0.9, 0]} s={[1.1, 1.4, 1.7]} c="#e63946" />
    <Sign p={[0, 1.2, 0.95]} w={3.2} h={0.9} text="DIMAS FOODS" bg="#e63946" fg="#fff" />
    {[-1.4, 1.2, 2.6].map((x, i) => <Cyl key={i} p={[x, 0.35, 0.95]} r={0.35} h={0.2} c="#222" rot={[Math.PI / 2, 0, 0]} />)}
  </group>
)
export const FoodEmpire: React.FC = () => (
  <Scene cam={[0, 10, 46]} look={[0, 8, 0]} fov={60} bg="#1b1040" fog={['#2c1760', 30, 110]}>
    <ambientLight intensity={0.9} color="#9a86ff" />
    <Sun p={[-6, 20, 14]} c="#ffb4e6" i={1.3} />
    <Ground c="#2a2440" size={200} />
    <pointLight position={[0, 14, 6]} color="#ff4fa3" intensity={400} distance={60} />
    <pointLight position={[-8, 6, 8]} color="#38e1ff" intensity={200} distance={40} />
    {/* skyline */}
    {[[-16, 16, '#3b2f6e'], [-11, 22, '#4a3a86'], [-7, 13, '#35296a'], [8, 20, '#4a3a86'], [12, 27, '#3b2f6e'], [17, 15, '#35296a'], [-21, 24, '#4a3a86'], [22, 21, '#3b2f6e']].map(([x, h, c], i) => (
      <Tower key={i} p={[x as number, 0, -12 - (i % 3) * 4]} h={h as number} w={4} c={c as string} />
    ))}
    {/* main DIMAS FOODS tower */}
    <Box p={[0, 9, -4]} s={[10, 18, 5]} c="#51408f" />
    {Array.from({ length: 8 }).map((_, i) => <Box key={i} p={[0, 2 + i * 2, -1.45]} s={[8.4, 0.7, 0.05]} c="#ffe28a" emissive="#ffc94d" ei={0.8} />)}
    <Sign p={[0, 20.5, -1.2]} w={10} h={2.4} text="DIMAS FOODS" bg="#ff2d95" fg="#fff" glow />
    <Box p={[0, 19.1, -1.3]} s={[10.4, 0.3, 0.5]} c="#38e1ff" emissive="#38e1ff" />
    {/* rooftop platform */}
    <Box p={[0, 18.1, -1.5]} s={[10.8, 0.4, 3.6]} c="#2e2457" />
    {Array.from({ length: 12 }).map((_, i) => <Box key={i} p={[-5.1 + i * 0.93, 18.7, 0.2]} s={[0.1, 0.8, 0.1]} c="#38e1ff" emissive="#38e1ff" />)}
    {/* factories w/ chimneys */}
    <Box p={[-12, 2, 2]} s={[9, 4, 5]} c="#6b5ca5" /><Box p={[13, 2.5, 2]} s={[9, 5, 5]} c="#6b5ca5" />
    {[-14.5, -11.5].map((x, i) => <Cyl key={i} p={[x, 6, 2]} r={0.6} h={8} c="#8a7bc9" r2={0.45} />)}
    {[11, 14.5].map((x, i) => <Cyl key={i} p={[x, 7, 2]} r={0.6} h={9} c="#8a7bc9" r2={0.45} />)}
    {[-14.5, 11].map((x, i) => <Ball key={i} p={[x, 11, 2]} r={1.2} c="#ddd6ff" />)}
    <Sign p={[-12, 3.2, 4.55]} w={5} h={1.0} text="SAMBAL & KERUPUK" bg="#e76f51" fg="#fff" />
    {/* trucks on road */}
    <Box p={[0, 0.03, 8]} s={[80, 0.06, 6]} c="#161226" />
    <Truck p={[-8, 0, 8]} /><Truck p={[6, 0, 9]} />
    {Array.from({ length: 14 }).map((_, i) => <Box key={i} p={[-30 + i * 4.6, 0.08, 8]} s={[2, 0.02, 0.15]} c="#ffe28a" />)}
  </Scene>
)
