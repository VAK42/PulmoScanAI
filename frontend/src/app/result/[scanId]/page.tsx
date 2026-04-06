"use client";
import Link from "next/link";
import { Activity, Download, AlertCircle, RefreshCw, ArrowLeft, Loader2, Search } from "lucide-react";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { getScanResult, downloadReportPdf } from "@/services/scanService";
import { useScanPolling } from "@/hooks/useScanPolling";
import { useI18nStore } from "@/store/i18nStore";
import ReportCard from "@/components/reportCard/ReportCard";
const eftColors: Record<string, string> = {
  cancer: "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400 border-red-200 dark:border-red-800",
  malignant: "bg-red-100 text-red-700 dark:bg-red-900/30 dark:text-red-400 border-red-200 dark:border-red-800",
  benign: "bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-400 border-amber-200 dark:border-amber-800",
  infection: "bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-400 border-blue-200 dark:border-blue-800",
  normal: "bg-teal-100 text-teal-700 dark:bg-teal-900/30 dark:text-teal-400 border-teal-200 dark:border-teal-800",
};
function EfficientNet2DPanel({ probs, label, scanId, t }: { probs: Record<string, any>; label: string | null; scanId: string; t: (k: string) => string }) {
  if (!label) return null;
  const [viewMode, setViewMode] = useState<"heatmap" | "original" | "structural" | "circled">("heatmap");
  const bars = [
    { key: "cancer", labelText: t("eft.cancer"), color: "bg-red-500" },
    { key: "benign", labelText: t("eft.benign"), color: "bg-amber-500" },
    { key: "infection", labelText: t("eft.infection"), color: "bg-blue-500" },
    { key: "normal", labelText: t("eft.normal"), color: "bg-teal-500" },
  ];
  const labelClass = eftColors[label] ?? eftColors.normal;
  const imageUrl = viewMode === "heatmap" ? probs.gradCamUrl : viewMode === "original" ? probs.originalUrl : viewMode === "structural" ? probs.structuralUrl : probs.circledUrl;
  return (
    <div className="space-y-8">
      <div className="relative aspect-auto max-w-md mx-auto rounded overflow-hidden bg-slate-950 border border-slate-800 flex items-center justify-center group shadow-2xl">
        <img src={imageUrl} alt={t("res.2d.viz")} className="w-full h-full object-contain" />
        <div className="absolute inset-0 bg-gradient-to-t from-slate-950/40 to-transparent pointer-events-none" />
        <div className="absolute top-4 left-4 right-4 flex justify-center opacity-0 group-hover:opacity-100 transition-opacity z-10 scale-95 group-hover:scale-100 transition-all duration-300">
          <div className="flex bg-slate-900/90 backdrop-blur-md p-1 rounded-lg border border-white/10 shadow-[0_8px_30px_rgb(0,0,0,0.4)]">
            {(["heatmap", "original", "structural", "circled"] as const).map((m) => (
              <button key={m} onClick={() => setViewMode(m)} className={`px-3 py-1.5 rounded-md text-[11px] font-normal transition-all cursor-pointer ${viewMode === m ? "bg-teal-500/20 text-teal-400 border border-teal-500/30" : "text-slate-400 hover:text-white"}`}>{t(`eft.${m}`)}</button>
            ))}
          </div>
        </div>
        <div className="absolute bottom-4 left-4 right-4 flex items-center justify-between opacity-0 group-hover:opacity-100 transition-opacity">
          <span className="text-[10px] text-white/50 font-mono tracking-tighter tabular-nums">{viewMode === "heatmap" ? t("eft.heatmap") : viewMode === "original" ? t("eft.original") : viewMode === "structural" ? t("eft.structural") : t("eft.circled")} {t("eft.modeActive")}</span>
          <Search className="w-4 h-4 text-white/50" />
        </div>
      </div>
      <div className="p-4 rounded border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-900/50 space-y-3 shadow-sm">
        <div className="flex items-center justify-between">
          <span className="text-xs text-slate-500 dark:text-slate-400 font-medium flex items-center gap-1.5"><Activity className="w-3.5 h-3.5 text-teal-500" />{t("eft.label")}</span>
          <span className={`text-[10px] px-2 py-0.5 rounded border font-medium tracking-wider ${labelClass}`}>
            {t(`eft.badge`)} · {t(`eft.${label}` as any)}
          </span>
        </div>
        <div className="space-y-2">
          {bars.map(({ key, labelText, color }) => {
            const val = probs[key] ?? 0;
            return (
              <div key={key} className="flex items-center gap-2">
                <span className="w-20 text-[11px] text-slate-600 dark:text-slate-400 shrink-0">{labelText}</span>
                <div className="flex-1 h-1.5 bg-slate-200 dark:bg-slate-700 rounded-full overflow-hidden">
                  <div className={`h-full ${color} rounded-full transition-all duration-1000`} style={{ width: `${(val * 100).toFixed(1)}%` }} />
                </div>
                <span className="text-[11px] text-slate-500 w-9 text-right font-mono">{(val * 100).toFixed(1)}%</span>
              </div>
            )
          })}
        </div>
      </div>
    </div>
  )
}
export default function ResultPage() {
  const params = useParams();
  const scanId = params.scanId as string;
  const { currentStatus, errorMessage } = useScanPolling(scanId);
  const { t } = useI18nStore();
  const [result, setResult] = useState<any | null>(null);
  const [loading, setLoading] = useState(false);
  const [isDownloading, setIsDownloading] = useState(false);
  const [activeSliceIdx, setActiveSliceIdx] = useState(0);
  useEffect(() => {
    if (currentStatus?.toLowerCase() === "done" && scanId) {
      setLoading(true);
      getScanResult(scanId).then(setResult).finally(() => setLoading(false));
    }
  }, [currentStatus, scanId]);
  const handleDownloadPdf = async () => {
    if (!scanId || !result) return;
    setIsDownloading(true);
    try {
      const blob = await downloadReportPdf(scanId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      const dateStr = new Date(result.createdAt).toISOString().split("T")[0];
      a.download = `${result.patientName || "Unknown"}.${dateStr}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error(err);
    } finally {
      setIsDownloading(false);
    }
  };
  const btnBase = "flex items-center justify-center border transition-all cursor-pointer rounded text-sm disabled:opacity-50 transition-colors duration-200";
  const btnOutline = `${btnBase} border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:border-teal-500/50 hover:bg-teal-500/10`;
  const btnPrimary = `${btnBase} bg-slate-900 border-slate-900 text-white hover:bg-slate-800 dark:bg-white dark:border-white dark:text-slate-900 dark:hover:bg-slate-100`;
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors pb-12">
      <main className="max-w-5xl mx-auto px-6 py-12 animate-fade-in">
        {(currentStatus?.toLowerCase() === "pending" || currentStatus?.toLowerCase() === "processing") && (
          <div className="flex flex-col items-center justify-center py-24 gap-8">
            <div className="relative">
              <div className="w-24 h-24 border-4 border-slate-200 dark:border-slate-800 rounded-full" />
              <div className="absolute inset-0 w-24 h-24 border-4 border-transparent border-t-teal-600 dark:border-t-teal-400 rounded-full animate-spin" />
              <div className="absolute inset-3 w-18 h-18 border-4 border-transparent border-t-slate-400 dark:border-t-slate-600 rounded-full animate-spin" style={{ animationDirection: "reverse", animationDuration: "1.5s" }} />
            </div>
            <div className="text-center">
              <h2 className="text-2xl text-slate-900 dark:text-white font-light mb-2">
                {currentStatus === "pending" ? t("res.queued") : t("res.analyzing")}
              </h2>
              <p className="text-slate-500 dark:text-slate-400 font-light">
                {currentStatus === "pending" ? t("res.queued.desc") : t("res.analyzing.desc")}
              </p>
              <div className="flex items-center gap-2 justify-center mt-6">
                <div className="w-2 h-2 rounded bg-teal-600 dark:bg-teal-500 animate-pulse" />
                <span className="text-sm text-slate-500 font-light">{t("res.polling")}</span>
              </div>
            </div>
          </div>
        )}
        {currentStatus?.toLowerCase() === "failed" && (
          <div className="flex flex-col items-center justify-center py-24 gap-6">
            <div className="w-20 h-20 rounded bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 flex items-center justify-center">
              <AlertCircle className="w-10 h-10 text-red-500 dark:text-red-400" />
            </div>
            <h2 className="text-2xl text-slate-900 dark:text-white font-light">{t("res.fail")}</h2>
            <p className="text-red-600 dark:text-red-400 font-light">{errorMessage || t("res.fail.desc")}</p>
            <Link href="/upload" className={`${btnPrimary} px-10 py-3 tracking-wider font-medium`}>
              {t("res.retry")}
            </Link>
          </div>
        )}
        {currentStatus?.toLowerCase() === "done" && loading && (
          <div className="flex items-center justify-center py-24">
            <Loader2 className="w-12 h-12 text-teal-600 animate-spin" />
          </div>
        )}
        {currentStatus?.toLowerCase() === "done" && !loading && !result && (
          <div className="flex flex-col items-center justify-center py-24 gap-6">
            <div className="w-20 h-20 rounded bg-slate-100 dark:bg-slate-800 flex items-center justify-center">
              <Search className="w-10 h-10 text-slate-400" />
            </div>
            <h2 className="text-2xl text-slate-900 dark:text-white font-light">{t("res.noResults")}</h2>
            <p className="text-slate-500 dark:text-slate-400 text-center max-w-sm font-light">
              {t("res.noResults.desc")}
            </p>
            <button onClick={() => window.location.reload()} className={`${btnPrimary} px-10 py-3 tracking-wider font-medium`}>
              <RefreshCw className="w-4 h-4 mr-2" />
              {t("res.reload")}
            </button>
          </div>
        )}
        {currentStatus?.toLowerCase() === "done" && result && (
          <div className="space-y-10">
            <Link href="/dashboard" className="inline-flex items-center gap-2 text-slate-500 hover:text-teal-600 transition-colors mb-4 group">
              <ArrowLeft className="w-4 h-4 group-hover:-translate-x-1 transition-transform" />
              <span className="text-xs tracking-widest">{t("plan.backDash")}</span>
            </Link>
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-6 border-b border-slate-200 dark:border-slate-800 pb-8">
              <div>
                <h1 className="text-4xl text-slate-900 dark:text-white font-light italic tracking-tight">{t("res.title")}</h1>
                <p className="text-slate-500 dark:text-slate-400 mt-1 font-light">{result.patientName} · {new Date(result.createdAt).toLocaleDateString()}</p>
              </div>
              <button onClick={handleDownloadPdf} disabled={isDownloading} className={`${btnOutline} px-8 py-3 gap-2 font-medium tracking-wider`}>
                {isDownloading ? <Loader2 className="w-4 h-4 animate-spin text-teal-500" /> : <Download className="w-4 h-4 text-teal-500" />}
                {t("res.export")}
              </button>
            </div>
            <ReportCard result={result} />
            {result.findings && result.findings.is2D && (
              <div className="space-y-10 pt-6 animate-fade-in">
                <div className="border-l-4 border-teal-500 pl-6">
                  <h2 className="text-2xl text-slate-900 dark:text-white font-light italic">{t("res.2d.viz")}</h2>
                  <p className="text-slate-500 dark:text-slate-400 text-sm font-light">{t("res.eft.2dDesc")}</p>
                </div>
                {result.findings.isZip && result.findings.topSlices && (
                  <div className="flex flex-wrap gap-2 justify-center">
                    {result.findings.topSlices.map((s: any, idx: number) => (
                      <button key={idx} onClick={() => setActiveSliceIdx(idx)} className={`px-5 py-2 rounded border text-xs tracking-wider transition-all cursor-pointer ${activeSliceIdx === idx ? "bg-teal-50 dark:bg-teal-900/20 text-teal-600 dark:text-teal-400 border-teal-500/30 font-medium scale-105 shadow-sm" : "border-slate-200 dark:border-slate-800 text-slate-500 bg-white/5 hover:border-teal-500/50"}`}>
                        {t("res.slice")} #{s.sliceIdx + 1}
                      </button>
                    ))}
                  </div>
                )}
                <div className="max-w-2xl mx-auto">
                  <EfficientNet2DPanel 
                    probs={result.findings.isZip ? result.findings.topSlices[activeSliceIdx].probabilities : result.findings.probabilities} 
                    label={result.findings.isZip ? (result.findings.topSlices[activeSliceIdx].nodules[0]?.riskLabel) : result.highestRiskLabel} 
                    scanId={scanId} t={t} 
                  />
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  )
}