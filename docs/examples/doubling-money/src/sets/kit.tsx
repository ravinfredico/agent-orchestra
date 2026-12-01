import React, { useMemo } from 'react'
import { ThreeCanvas } from '@remotion/three'
import * as THREE from 'three'
import { useVideoConfig } from 'remotion'

export type V3 = [number, number, number]
export const Box: React.FC<{ p: V3; s: V3; c: string; r?: V3; emissive?: string; ei?: number }> = ({ p, s, c, r, emissive, ei = 1 }) => (
  <mesh position={p} rotation={r} castShadow receiveShadow>
    <boxGeometry args={s} />
    <meshStandardMaterial color={c} emissive={emissive ?? '#000'} emissiveIntensity={emissive ? ei : 0} roughness={0.8} />
  </mesh>
)
export const Cyl: React.FC<{ p: V3; r: number; h: number; c: string; r2?: number; rot?: V3; emissive?: string; seg?: number }> = ({ p, r, h, c, r2, rot, emissive, seg = 20 }) => (
  <mesh position={p} rotation={rot} castShadow>
    <cylinderGeometry args={[r2 ?? r, r, h, seg]} />
    <meshStandardMaterial color={c} emissive={emissive ?? '#000'} emissiveIntensity={emissive ? 1 : 0} roughness={0.7} />
  </mesh>
)
export const Ball: React.FC<{ p: V3; r: number; c: string; emissive?: string }> = ({ p, r, c, emissive }) => (
  <mesh position={p} castShadow>
    <sphereGeometry args={[r, 20, 16]} />
    <meshStandardMaterial color={c} emissive={emissive ?? '#000'} emissiveIntensity={emissive ? 1 : 0} roughness={0.7} />
  </mesh>
)
export const Sign: React.FC<{ p: V3; w: number; h: number; text: string; bg: string; fg: string; glow?: boolean; r?: V3 }> = ({ p, w, h, text, bg, fg, glow, r }) => {
  const tex = useMemo(() => {
    const cv = document.createElement('canvas'); cv.width = 1024; cv.height = Math.round(1024 * h / w)
    const x = cv.getContext('2d')!
    x.fillStyle = bg; x.fillRect(0, 0, cv.width, cv.height)
    x.fillStyle = fg; x.font = `900 ${cv.height * 0.55}px Arial`; x.textAlign = 'center'; x.textBaseline = 'middle'
    x.fillText(text, cv.width / 2, cv.height / 2 + 4, cv.width * 0.92)
    const t = new THREE.CanvasTexture(cv); t.colorSpace = THREE.SRGBColorSpace; return t
  }, [text, bg, fg, w, h])
  return (
    <mesh position={p} rotation={r}>
      <boxGeometry args={[w, h, 0.12]} />
      <meshStandardMaterial map={tex} emissiveMap={glow ? tex : null} emissive={glow ? '#fff' : '#000'} emissiveIntensity={glow ? 1.1 : 0} />
    </mesh>
  )
}
export const Ground: React.FC<{ c: string; size?: number; y?: number }> = ({ c, size = 80, y = 0 }) => (
  <mesh rotation={[-Math.PI / 2, 0, 0]} position={[0, y, 0]} receiveShadow>
    <planeGeometry args={[size, size]} /><meshStandardMaterial color={c} roughness={1} />
  </mesh>
)
export const Stool: React.FC<{ p: V3; c?: string }> = ({ p, c = '#e63946' }) => (
  <group position={p}>
    <Cyl p={[0, 0.5, 0]} r={0.35} h={0.1} c={c} />
    {[[-0.2, -0.2], [0.2, -0.2], [-0.2, 0.2], [0.2, 0.2]].map(([x, z], i) => <Cyl key={i} p={[x, 0.25, z]} r={0.04} h={0.5} c="#555" />)}
  </group>
)
export const Moto: React.FC<{ p: V3; c: string; ry?: number }> = ({ p, c, ry = 0 }) => (
  <group position={p} rotation={[0, ry, 0]}>
    <Cyl p={[0, 0.4, 0.8]} r={0.4} h={0.2} c="#222" rot={[0, 0, Math.PI / 2]} />
    <Cyl p={[0, 0.4, -0.8]} r={0.4} h={0.2} c="#222" rot={[0, 0, Math.PI / 2]} />
    <Box p={[0, 0.75, -0.1]} s={[0.5, 0.4, 1.4]} c={c} />
    <Box p={[0, 1.0, -0.5]} s={[0.46, 0.14, 0.8]} c="#222" />
    <Box p={[0, 1.15, 0.7]} s={[0.9, 0.08, 0.1]} c="#999" />
    <Box p={[0, 0.8, 0.8]} s={[0.12, 0.7, 0.12]} c="#999" r={[0.3, 0, 0]} />
  </group>
)
export const Lantern: React.FC<{ p: V3; s?: number }> = ({ p, s = 1 }) => (
  <group position={p} scale={s}>
    <Ball p={[0, 0, 0]} r={0.35} c="#e0312b" emissive="#ff3a2a" />
    <Box p={[0, 0.38, 0]} s={[0.2, 0.08, 0.2]} c="#e9c46a" />
    <Box p={[0, -0.38, 0]} s={[0.2, 0.08, 0.2]} c="#e9c46a" />
    <Cyl p={[0, -0.6, 0]} r={0.03} h={0.4} c="#e9c46a" />
  </group>
)
export const Scene: React.FC<{ children: React.ReactNode; cam: V3; look: V3; fov?: number; bg: string; fog?: [string, number, number] }> = ({ children, cam, look, fov = 50, bg, fog }) => {
  const { width, height } = useVideoConfig()
  return (
    <ThreeCanvas width={width} height={height} shadows camera={{ position: cam, fov, near: 0.1, far: 400 }}
      onCreated={({ camera, scene }) => { camera.lookAt(...look); scene.background = new THREE.Color(bg); if (fog) scene.fog = new THREE.Fog(fog[0], fog[1], fog[2]) }}>
      {children}
    </ThreeCanvas>
  )
}
export const Sun: React.FC<{ p?: V3; c?: string; i?: number }> = ({ p = [8, 14, 8], c = '#fff', i = 2 }) => (
  <directionalLight position={p} color={c} intensity={i} castShadow shadow-mapSize={[1024, 1024]} shadow-camera-left={-20} shadow-camera-right={20} shadow-camera-top={20} shadow-camera-bottom={-20} />
)
export const Tarp: React.FC<{ p: V3; s: V3; c: string; r?: V3 }> = ({ p, s, c, r }) => <Box p={p} s={s} c={c} r={r} />
