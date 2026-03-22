"use client";
import { useI18nStore } from "@/store/i18nStore";
import { useState } from "react";
import { baseUrl } from "@/services/apiClient";
interface GradCamOverlayProps {
  scanId: string;
  noduleId: number;
}
export default function GradCamOverlay({ scanId, noduleId }: GradCamOverlayProps) {
  const { t } = useI18nStore();
  const [activePlane, setActivePlane] = useState<"axial" | "coronal" | "sagittal">("axial");
  const [opacity, setOpacity] = useState(0.7);
  const imageUrl = `${baseUrl}/scan/${scanId}/gradcam/${noduleId}/${activePlane}`;
  return (
    <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors">
      <div className="flex items-center gap-2 mb-6 bg-slate-50 dark:bg-slate-950 p-1.5 rounded border border-slate-200 dark:border-slate-800">
        {(["axial", "coronal", "sagittal"] as const).map((plane) => (
          <button
            key={plane}
            onClick={() => setActivePlane(plane)}
            className={`flex-1 px-4 py-2 rounded text-sm transition-all ${activePlane === plane ? "bg-white dark:bg-slate-800 text-teal-700 dark:text-teal-400 shadow-sm border border-slate-200 dark:border-slate-700" : "text-slate-500 hover:text-slate-900 dark:hover:text-white hover:bg-slate-100 dark:hover:bg-slate-800/50"}`}
          >
            {t(`cam.${plane}` as any)}
          </button>
        ))}
      </div>
      <div className="relative aspect-square max-h-64 mx-auto rounded overflow-hidden bg-slate-950 border border-slate-800 flex items-center justify-center">
        <img
          src={imageUrl}
          alt={`Grad-CAM ${activePlane}`}
          className="w-full h-full object-contain"
          style={{ opacity }}
        />
        <div className="absolute inset-0 pointer-events-none" style={{ backgroundImage: 'linear-gradient(rgba(255,255,255,0.05) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.05) 1px, transparent 1px)', backgroundSize: '10% 10%' }} />
      </div>
      <div className="flex items-center gap-4 mt-6 px-2">
        <span className="text-xs text-slate-500 uppercase tracking-wider">{t("cam.opacity")}</span>
        <input
          type="range"
          min="0"
          max="1"
          step="0.1"
          value={opacity}
          onChange={(e) => setOpacity(parseFloat(e.target.value))}
          className="flex-1 accent-teal-600 dark:accent-teal-500"
        />
        <span className="text-xs text-slate-500 w-8 text-right">{Math.round(opacity * 100)}%</span>
      </div>
    </div>
  )
}