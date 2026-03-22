"use client";
import dynamic from "next/dynamic";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { getScanResult, getReportPdfUrl } from "@/services/scanService";
import { useScanPolling } from "@/hooks/useScanPolling";
import { useI18nStore } from "@/store/i18nStore";
import { ScanResult } from "@/types";
import GradCamOverlay from "@/components/gradCamOverlay/GradCamOverlay";
import ReportCard from "@/components/reportCard/ReportCard";
const NoduleViewer3D = dynamic(() => import("@/components/noduleViewer3D/NoduleViewer3D"), { ssr: false });
export default function ResultPage() {
  const params = useParams();
  const scanId = params.scanId as string;
  const { currentStatus, errorMessage } = useScanPolling(scanId);
  const { t } = useI18nStore();
  const [result, setResult] = useState<ScanResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [reportPdfUrl, setReportPdfUrl] = useState<string | null>(null);
  useEffect(() => {
    if (currentStatus === "done" && scanId) {
      setLoading(true);
      getScanResult(scanId)
        .then(setResult)
        .finally(() => setLoading(false));
      getReportPdfUrl(scanId).then(setReportPdfUrl);
    }
  }, [currentStatus, scanId]);
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors">
      <main className="max-w-5xl mx-auto px-6 py-12 animate-fade-in">
        {(currentStatus === "pending" || currentStatus === "processing") && (
          <div className="flex flex-col items-center justify-center py-24 gap-8">
            <div className="relative">
              <div className="w-24 h-24 border-4 border-slate-200 dark:border-slate-800 rounded" />
              <div className="absolute inset-0 w-24 h-24 border-4 border-transparent border-t-teal-600 dark:border-t-teal-400 rounded animate-spin" />
              <div className="absolute inset-3 w-18 h-18 border-4 border-transparent border-t-slate-400 dark:border-t-slate-600 rounded animate-spin" style={{ animationDirection: "reverse", animationDuration: "1.5s" }} />
            </div>
            <div className="text-center">
              <h2 className="text-2xl text-slate-900 dark:text-white mb-2">
                {currentStatus === "pending" ? t("res.queued") : t("res.analyzing")}
              </h2>
              <p className="text-slate-600 dark:text-slate-400 ">
                {currentStatus === "pending" ? t("res.queued.desc") : t("res.analyzing.desc")}
              </p>
              <div className="flex items-center gap-2 justify-center mt-6">
                <div className="w-2 h-2 rounded bg-teal-600 dark:bg-teal-500 animate-pulse" />
                <span className="text-sm text-slate-500 uppercase tracking-wider">{t("res.polling")}</span>
              </div>
            </div>
          </div>
        )}
        {currentStatus === "failed" && (
          <div className="flex flex-col items-center justify-center py-24 gap-6">
            <div className="w-20 h-20 rounded bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 flex items-center justify-center">
              <svg className="w-10 h-10 text-red-500 dark:text-red-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </div>
            <h2 className="text-2xl text-slate-900 dark:text-white">{t("res.fail")}</h2>
            <p className="text-red-600 dark:text-red-400 ">{errorMessage || t("res.fail.desc")}</p>
            <Link href="/upload" className="bg-slate-900 hover:bg-slate-800 dark:bg-white dark:hover:bg-slate-100 dark:text-slate-900 text-white px-8 py-3 rounded transition-colors">
              {t("res.retry")}
            </Link>
          </div>
        )}
        {currentStatus === "done" && loading && (
          <div className="flex items-center justify-center py-24">
            <div className="w-12 h-12 border-4 border-teal-500/30 border-t-teal-600 dark:border-t-teal-400 rounded animate-spin" />
          </div>
        )}
        {currentStatus === "done" && result && (
          <div className="space-y-8">
            <div className="flex flex-col sm:flex-row items-start sm:items-center justify-between gap-4">
              <h1 className="text-3xl text-slate-900 dark:text-white">{t("res.title")}</h1>
              <a
                href={reportPdfUrl || "#"}
                target="_blank"
                rel="noopener noreferrer"
                className={`bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 hover:border-teal-500 dark:hover:border-teal-500 text-slate-700 dark:text-slate-300 px-6 py-2.5 rounded text-sm flex items-center gap-2 transition-colors shadow-sm ${!reportPdfUrl ? "opacity-50 cursor-not-allowed" : ""}`}
                onClick={(e) => !reportPdfUrl && e.preventDefault()}
              >
                {t("res.export")}
              </a>
            </div>
            <ReportCard result={result} />
            {result.nodules.length > 0 && (
              <div className="space-y-6 pt-4">
                <div>
                  <h2 className="text-2xl text-slate-900 dark:text-white">{t("res.viz.title")}</h2>
                  <p className="text-slate-500 dark:text-slate-400 mt-1">{t("res.viz.desc")}</p>
                </div>
                <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                  {result.nodules.map((nodule) => (
                    <div key={nodule.id} className="space-y-4">
                      <div className="flex items-center gap-3">
                        <div className="w-6 h-6 rounded bg-slate-200 dark:bg-slate-800 flex items-center justify-center text-xs text-slate-600 dark:text-slate-400">
                          #{nodule.id}
                        </div>
                        <h3 className="text-sm text-slate-700 dark:text-slate-300 uppercase tracking-wider">
                          {t("res.inspect")}
                        </h3>
                      </div>
                      <NoduleViewer3D
                        centerX={nodule.centerXMm}
                        centerY={nodule.centerYMm}
                        centerZ={nodule.centerZMm}
                        diameterMm={nodule.diameterMm}
                        riskLabel={nodule.riskLabel}
                        bboxX1={nodule.bboxX1}
                        bboxY1={nodule.bboxY1}
                        bboxZ1={nodule.bboxZ1}
                        bboxX2={nodule.bboxX2}
                        bboxY2={nodule.bboxY2}
                        bboxZ2={nodule.bboxZ2}
                      />
                      <GradCamOverlay
                        scanId={scanId}
                        noduleId={nodule.id}
                      />
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}
      </main>
    </div>
  )
}