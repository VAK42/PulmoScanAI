"use client";
import { X, Layers, Activity, Search } from "lucide-react";
import { useI18nStore } from "@/store/i18nStore";
import { NoduleResult } from "@/types";
import { useState } from "react";
interface NoduleDetailModalProps {
  nodule: NoduleResult;
  onClose: () => void;
}
export default function NoduleDetailModal({ nodule, onClose }: NoduleDetailModalProps) {
  const { t } = useI18nStore();
  const [viewMode, setViewMode] = useState<"gradcam" | "raw">("gradcam");
  const probs = [
    { key: "cancer", label: t("eft.cancer"), val: nodule.efficientnetCancer, color: "bg-red-500" },
    { key: "benign", label: t("eft.benign"), val: nodule.efficientnetBenign, color: "bg-amber-500" },
    { key: "infection", label: t("eft.infection"), val: nodule.efficientnetInfection, color: "bg-blue-500" },
    { key: "normal", label: t("eft.normal"), val: nodule.efficientnetNormal, color: "bg-teal-500" },
  ];
  const images = [
    { label: t("card.table.axial"), url: viewMode === "gradcam" ? nodule.gradCamUrlAxial : nodule.rawPatchUrl },
    { label: t("card.table.coronal"), url: viewMode === "gradcam" ? nodule.gradCamUrlCoronal : nodule.rawPatchUrl },
    { label: t("card.table.sagittal"), url: viewMode === "gradcam" ? nodule.gradCamUrlSagittal : nodule.rawPatchUrl },
  ];
  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in">
      <div className="bg-white dark:bg-slate-900 w-full max-w-4xl rounded shadow-2xl border border-slate-200 dark:border-slate-800 overflow-hidden flex flex-col max-h-[90vh]">
        <div className="p-6 border-b border-slate-100 dark:border-slate-800 flex items-center justify-between">
          <div>
            <h2 className="text-xl text-slate-900 dark:text-white font-light italic">{t("card.det")} #{nodule.id.slice(0, 8)}</h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1 tracking-widest">{t("card.table.pos")}: ({nodule.centerXMm.toFixed(1)}, {nodule.centerYMm.toFixed(1)}, {nodule.centerZMm.toFixed(1)})</p>
          </div>
          <button onClick={onClose} className="p-2 rounded hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors cursor-pointer"><X className="w-5 h-5 text-slate-500" /></button>
        </div>
        <div className="flex-1 overflow-y-auto p-6 space-y-8">
          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="text-sm text-slate-400 tracking-widest flex items-center gap-2"><Layers className="w-4 h-4 text-teal-500" />{t("res.3d.viz")}</h3>
              <div className="flex bg-slate-100 dark:bg-slate-800 p-0.5 rounded border border-slate-200 dark:border-slate-700">
                <button onClick={() => setViewMode("gradcam")} className={`px-4 py-1.5 rounded text-[10px] transition-all cursor-pointer ${viewMode === "gradcam" ? "bg-white dark:bg-slate-700 text-teal-600 shadow-sm" : "text-slate-500 hover:text-slate-700"}`}>{t("eft.heatmap")}</button>
              </div>
            </div>
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
              {images.map((img, idx) => (
                <div key={idx} className="space-y-2">
                  <div className="aspect-square bg-slate-950 rounded border border-slate-800 overflow-hidden flex items-center justify-center relative group">
                    {img.url ? (<img src={img.url} alt={img.label} className="w-full h-full object-contain" />) : (<div className="text-[10px] text-slate-600 italic">{t("res.noImg")}</div>)}
                    <div className="absolute top-2 left-2 px-2 py-0.5 bg-slate-900/80 rounded text-[9px] text-white tracking-tighter border border-white/10">{img.label}</div>
                  </div>
                </div>
              ))}
            </div>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-8 pt-4">
            <div className="space-y-4">
              <h3 className="text-sm text-slate-400 tracking-widest flex items-center gap-2"><Activity className="w-4 h-4 text-teal-500" />{t("eft.label")}</h3>
              <div className="space-y-3 p-4 bg-slate-50 dark:bg-slate-800/40 rounded border border-slate-100 dark:border-slate-800">
                {probs.map((p) => (
                  <div key={p.key} className="space-y-1.5">
                    <div className="flex items-center justify-between text-[11px]">
                      <span className="text-slate-600 dark:text-slate-400 capitalize">{p.label}</span>
                      <span className="text-slate-900 dark:text-white font-mono">{( (p.val || 0) * 100 ).toFixed(1)}%</span>
                    </div>
                    <div className="h-1 bg-slate-200 dark:bg-slate-700 rounded overflow-hidden">
                      <div className={`h-full ${p.color} rounded transition-all duration-1000`} style={{ width: `${( (p.val || 0) * 100 ).toFixed(1)}%` }} />
                    </div>
                  </div>
                ))}
              </div>
            </div>
            <div className="space-y-4">
              <h3 className="text-sm text-slate-400 tracking-widest flex items-center gap-2"><Search className="w-4 h-4 text-teal-500" />{t("card.table.det")}</h3>
              <div className="grid grid-cols-2 gap-4">
                <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded border border-slate-100 dark:border-slate-800 text-center">
                  <div className="text-[10px] text-slate-400 mb-1">{t("card.table.diam")}</div>
                  <div className="text-xl text-slate-900 dark:text-white">{nodule.diameterMm.toFixed(1)}MM</div>
                </div>
                <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded border border-slate-100 dark:border-slate-800 text-center">
                  <div className="text-[10px] text-slate-400 mb-1">{t("card.table.risk")}</div>
                  <div className="text-xl text-teal-600 dark:text-teal-400">{(nodule.riskScore! * 100).toFixed(1)}%</div>
                </div>
                {nodule.growthRateMmPerMonth !== null && (
                  <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded border border-slate-100 dark:border-slate-800 text-center">
                    <div className="text-[10px] text-slate-400 mb-1">{t("card.table.growth")}</div>
                    <div className={`text-xl ${nodule.growthRateMmPerMonth > 0 ? "text-red-500" : "text-teal-500"}`}>{nodule.growthRateMmPerMonth > 0 ? "+" : ""}{nodule.growthRateMmPerMonth.toFixed(2)} MM/MO</div>
                  </div>
                )}
                <div className="p-3 bg-slate-50 dark:bg-slate-800/40 rounded border border-slate-100 dark:border-slate-800 text-center">
                  <div className="text-[10px] text-slate-400 mb-1">{t("card.table.isotropic")}</div>
                  <div className="text-xl text-slate-900 dark:text-white uppercase">{nodule.isotropicSpacing.toFixed(2)} MM</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  )
}