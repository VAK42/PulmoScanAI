"use client";
import * as THREE from "three";
import { OrbitControls, PerspectiveCamera, Text, ContactShadows, Stars } from "@react-three/drei";
import { OBJLoader } from "three/examples/jsm/loaders/OBJLoader.js";
import { useMemo, Suspense, useEffect, useState } from "react";
import { NoduleResult, ScanResult, Nodule3D } from "@/types";
import { Canvas, useLoader } from "@react-three/fiber";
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
function Nodule3DSphere({ nodule, index, offset, onClick }: { nodule: Nodule3D; index: number; offset: THREE.Vector3; onClick: () => void }) {
  const color = useMemo(() => {
    if (nodule.risk_score >= 0.7) return "#ef4444";
    if (nodule.risk_score >= 0.4) return "#f59e0b";
    return "#10b981";
  }, [nodule.risk_score]);
  const radius = Math.max(nodule.diameter_mm * 0.4, 2);
  const pos: [number, number, number] = [
    nodule.center_vox[0] - offset.x,
    nodule.center_vox[1] - offset.y,
    nodule.center_vox[2] - offset.z,
  ];
  return (
    <mesh position={pos} onClick={onClick} onPointerOver={() => (document.body.style.cursor = "pointer")} onPointerOut={() => (document.body.style.cursor = "auto")}>
      <sphereGeometry args={[radius, 16, 12]} />
      <meshPhongMaterial color={color} transparent opacity={0.9} />
      <Suspense fallback={null}>
        <Text position={[0, radius + 0.5, 0]} fontSize={2} color="white" anchorX="center" anchorY="middle">#{index + 1}</Text>
      </Suspense>
    </mesh>
  );
}
function LungMesh({ url, onCenter }: { url: string; onCenter: (center: THREE.Vector3, size: THREE.Vector3) => void }) {
  const obj = useLoader(OBJLoader, url);
  const [processed, setProcessed] = useState<THREE.Group | null>(null);
  useEffect(() => {
    const clone = obj.clone();
    const box = new THREE.Box3().setFromObject(clone);
    const center = new THREE.Vector3();
    const size = new THREE.Vector3();
    box.getCenter(center);
    box.getSize(size);
    clone.traverse((child) => {
      if ((child as THREE.Mesh).isMesh) {
        const mesh = child as THREE.Mesh;
        mesh.material = new THREE.MeshPhongMaterial({
          color: 0x378add,
          transparent: true,
          opacity: 0.13,
          side: THREE.DoubleSide,
          wireframe: false,
        });
      }
    });
    clone.position.set(-center.x, -center.y, -center.z);
    onCenter(center, size);
    setProcessed(clone);
  }, [obj]);
  if (!processed) return null;
  return (
    <>
      <primitive object={processed} />
      <primitive object={processed.clone()} >
        {processed.children.map((_, i) => (
          <meshBasicMaterial key={i} color={0x378add} wireframe transparent opacity={0.06} />
        ))}
      </primitive>
    </>
  );
}
function Scene3D({ result, onNoduleClick }: NoduleVisualizer3DProps) {
  const [meshCenter, setMeshCenter] = useState(new THREE.Vector3());
  const [meshSize, setMeshSize] = useState(new THREE.Vector3(100, 100, 100));
  const maxDim = Math.max(meshSize.x, meshSize.y, meshSize.z);
  const cameraZ = maxDim * 1.8;
  const nodules3d = result.nodulesJson3d;
  const objUrl = result.objMeshUrl;
  return (
    <>
      <PerspectiveCamera makeDefault position={[0, 0, cameraZ]} fov={45} />
      <OrbitControls enableDamping dampingFactor={0.05} />
      <ambientLight intensity={0.5} />
      <pointLight position={[100, 200, 300]} intensity={0.8} />
      <Suspense fallback={null}>
        <Stars radius={300} depth={50} count={5000} factor={4} saturation={0} fade speed={1} />
      </Suspense>
      {objUrl && nodules3d && (
        <Suspense fallback={null}>
          <LungMesh url={objUrl} onCenter={(c, s) => { setMeshCenter(c); setMeshSize(s); }} />
          {nodules3d.map((n, i) => (
            <Nodule3DSphere key={i} nodule={n} index={i} offset={meshCenter} onClick={() => onNoduleClick(result.nodules[i])} />
          ))}
        </Suspense>
      )}
      {!objUrl && (
        <group position={[-(result.volumeWidth || 512) / 20, -(result.volumeHeight || 512) / 20, -(result.volumeDepth || 100) / 20]}>
          {result.nodules.map((n) => (<NoduleSphere key={n.id} nodule={n} onClick={() => onNoduleClick(n)} />))}
        </group>
      )}
      <ContactShadows opacity={0.4} scale={200} blur={2.4} far={4.5} />
    </>
  );
}
export default function NoduleVisualizer3D({ result, onNoduleClick }: NoduleVisualizer3DProps) {
  const { t } = useI18nStore();
  const hasMesh = !!result.objMeshUrl && !!result.nodulesJson3d;
  return (
    <div className="w-full aspect-[16/9] bg-slate-950 rounded border border-slate-800 shadow-xl overflow-hidden relative group">
      <div className="absolute top-4 left-4 z-10 space-y-1">
        <h3 className="text-xs text-white/50 tracking-[0.2em]">{t("res.viz.engine")}</h3>
        <div className="text-[10px] text-teal-500/80 tracking-widest italic flex items-center gap-2"><div className="w-1.5 h-1.5 rounded bg-teal-500 animate-pulse" />{hasMesh ? t("res.viz.environment") + " · MESH" : t("res.viz.environment")}</div>
      </div>
      <Canvas shadows={false}>
        <Scene3D result={result} onNoduleClick={onNoduleClick} />
      </Canvas>
      <div className="absolute bottom-4 right-4 z-10 flex gap-4 opacity-0 group-hover:opacity-100 transition-opacity">
        <div className="flex items-center gap-1.5"><div className="w-2 h-2 rounded bg-red-500" /><span className="text-[9px] text-white/60">{t("res.viz.high")}</span></div>
        <div className="flex items-center gap-1.5"><div className="w-2 h-2 rounded bg-amber-500" /><span className="text-[9px] text-white/60">{t("res.viz.caution")}</span></div>
        <div className="flex items-center gap-1.5"><div className="w-2 h-2 rounded bg-teal-500" /><span className="text-[9px] text-white/60">{t("res.viz.baseline")}</span></div>
      </div>
    </div>
  )
}