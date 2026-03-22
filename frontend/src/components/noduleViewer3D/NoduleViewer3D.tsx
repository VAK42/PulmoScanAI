"use client";
import { OrbitControls, Text } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";
interface NoduleViewer3DProps {
  centerX: number;
  centerY: number;
  centerZ: number;
  diameterMm: number;
  riskLabel: string | null;
  bboxX1: number;
  bboxY1: number;
  bboxZ1: number;
  bboxX2: number;
  bboxY2: number;
  bboxZ2: number;
}
function NoduleVolume({ diameterMm, riskLabel, w, h, d }: { diameterMm: number; riskLabel: string | null, w: number, h: number, d: number }) {
  const color = riskLabel === "malignant" ? "#ef4444" : "#f59e0b";
  const radius = Math.max(0.25, diameterMm / 20);
  const boxW = Math.max(0.5, w / 10);
  const boxH = Math.max(0.5, h / 10);
  const boxD = Math.max(0.5, d / 10);
  return (
    <group>
      <mesh>
        <sphereGeometry args={[radius, 32, 32]} />
        <meshStandardMaterial color={color} transparent opacity={0.6} roughness={0.3} metalness={0.1} />
      </mesh>
      <mesh>
        <boxGeometry args={[boxW, boxH, boxD]} />
        <meshStandardMaterial color={"#14b8a6"} transparent opacity={0.4} wireframe />
      </mesh>
      <Text position={[0, boxH / 2 + 0.3, 0]} fontSize={0.25} color="white" anchorX="center" anchorY="bottom">
        {`Lim: ${(w).toFixed(1)} x ${(h).toFixed(1)} x ${(d).toFixed(1)} mm`}
      </Text>
    </group>
  )
}
export default function NoduleViewer3D(props: NoduleViewer3DProps) {
  const w = Math.max(1, props.bboxX2 - props.bboxX1);
  const h = Math.max(1, props.bboxY2 - props.bboxY1);
  const d = Math.max(1, props.bboxZ2 - props.bboxZ1);
  return (
    <div className="h-64 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 overflow-hidden shadow-sm transition-colors relative cursor-grab active:cursor-grabbing">
      <Canvas camera={{ position: [0, 0, 5], fov: 50 }}>
        <ambientLight intensity={0.5} />
        <directionalLight position={[5, 5, 5]} intensity={1} />
        <directionalLight position={[-5, -5, -5]} intensity={0.3} />
        <NoduleVolume diameterMm={props.diameterMm} riskLabel={props.riskLabel} w={w} h={h} d={d} />
        <OrbitControls enableZoom enablePan={false} autoRotate autoRotateSpeed={2} />
        <gridHelper args={[10, 10, "rgba(255,255,255,0.1)", "rgba(255,255,255,0.05)"]} />
      </Canvas>
    </div>
  )
}