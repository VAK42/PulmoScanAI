"use client";
import { useMemo, Suspense } from "react";
import { OrbitControls, PerspectiveCamera, Text, ContactShadows, Stars } from "@react-three/drei";
import { Canvas } from "@react-three/fiber";
import { NoduleResult, ScanResult } from "@/types";
import { useI18nStore } from "@/store/i18nStore";
interface NoduleVisualizer3DProps {
  result: ScanResult;
  onNoduleClick: (nodule: NoduleResult) => void;
}
function NoduleSphere({ nodule, onClick }: { nodule: NoduleResult; onClick: () => void }) {
  const color = useMemo(() => {
    const risk = nodule.riskScore || 0;
    if (risk > 0.7) return "#ef4444";
    if (risk > 0.4) return "#f59e0b";
    return "#10b981";
  }, [nodule.riskScore]);
  return (
    <mesh position={[nodule.centerXMm / 10, nodule.centerYMm / 10, nodule.centerZMm / 10]} onClick={onClick} onPointerOver={() => (document.body.style.cursor = "pointer")} onPointerOut={() => (document.body.style.cursor = "auto")}>
      <sphereGeometry args={[nodule.diameterMm / 20, 32, 32]} />
      <meshStandardMaterial color={color} emissive={color} emissiveIntensity={0.4} roughness={0.2} metalness={0.8} />
      <Suspense fallback={null}>
        <Text position={[0, nodule.diameterMm / 15 + 0.2, 0]} fontSize={0.15} color="white" anchorX="center" anchorY="middle" fontStyle="italic">{nodule.id.slice(0, 4)}</Text>
      </Suspense>
    </mesh>
  );
}
export default function NoduleVisualizer3D({ result, onNoduleClick }: NoduleVisualizer3DProps) {
  const { t } = useI18nStore();
  const { volumeWidth, volumeHeight, volumeDepth } = result;
  const volW = (volumeWidth || 512) / 10;
  const volH = (volumeHeight || 512) / 10;
  const volD = (volumeDepth || 100) / 10;
  return (
    <div className="w-full aspect-[16/9] bg-slate-950 rounded border border-slate-800 shadow-xl overflow-hidden relative group">
      <div className="absolute top-4 left-4 z-10 space-y-1">
        <h3 className="text-xs text-white/50 tracking-[0.2em]">{t("res.viz.engine")}</h3>
        <div className="text-[10px] text-teal-500/80 tracking-widest italic flex items-center gap-2"><div className="w-1.5 h-1.5 rounded bg-teal-500 animate-pulse" />{t("res.viz.environment")}</div>
      </div>
      <Canvas shadows={false}>
        <PerspectiveCamera makeDefault position={[volW, volH, volD * 2.5]} fov={45} />
        <OrbitControls enableDamping dampingFactor={0.05} />
        <ambientLight intensity={0.5} />
        <pointLight position={[10, 10, 10]} intensity={1} />
        <Suspense fallback={null}>
          <Stars radius={100} depth={50} count={5000} factor={4} saturation={0} fade speed={1} />
        </Suspense>
        <group position={[-volW / 2, -volH / 2, -volD / 2]}>
          {result.nodules.map((n) => (<NoduleSphere key={n.id} nodule={n} onClick={() => onNoduleClick(n)} />))}
        </group>
        <ContactShadows opacity={0.4} scale={20} blur={2.4} far={4.5} />
      </Canvas>
      <div className="absolute bottom-4 right-4 z-10 flex gap-4 opacity-0 group-hover:opacity-100 transition-opacity">
        <div className="flex items-center gap-1.5"><div className="w-2 h-2 rounded bg-red-500" /><span className="text-[9px] text-white/60">{t("res.viz.high")}</span></div>
        <div className="flex items-center gap-1.5"><div className="w-2 h-2 rounded bg-amber-500" /><span className="text-[9px] text-white/60">{t("res.viz.caution")}</span></div>
        <div className="flex items-center gap-1.5"><div className="w-2 h-2 rounded bg-teal-500" /><span className="text-[9px] text-white/60">{t("res.viz.baseline")}</span></div>
      </div>
    </div>
  )
}