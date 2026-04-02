"use client";
import { formatRiskScore, getRiskBgColor } from "@/utils/formatters";
import { ScanResult, NoduleResult } from "@/types";
import { useI18nStore } from "@/store/i18nStore";
import { useEffect, useState } from "react";
interface ReportCardProps {
  result: ScanResult;
}
export default function ReportCard({ result }: ReportCardProps) {
  const { t } = useI18nStore();
  const riskPercentage = result.overallRiskScore ? result.overallRiskScore * 100 : 0;
  const circumference = 2 * Math.PI * 60;
  const targetOffset = circumference - (riskPercentage / 100) * circumference;
  const [currentOffset, setCurrentOffset] = useState(circumference);
  useEffect(() => {
    const t = setTimeout(() => setCurrentOffset(targetOffset), 100);
    return () => clearTimeout(t);
  }, [targetOffset]);
  const riskColor = riskPercentage > 70 ? "#ef4444" : riskPercentage > 40 ? "#f59e0b" : "#10b981";
  return (
    <div className="space-y-6">
      {result.patientMeta && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors">
          <h3 className="text-sm font-medium text-slate-500 dark:text-slate-400 mb-4 uppercase tracking-widest">{t("card.profile.title")}</h3>
          <div className="grid grid-cols-2 lg:grid-cols-5 gap-6">
            <div className="space-y-1">
              <div className="text-xs text-slate-400 dark:text-slate-500 uppercase tracking-tighter">{t("card.profile.name")}</div>
              <div className="text-lg text-slate-900 dark:text-white font-light italic truncate">{result.patientName}</div>
            </div>
            <div className="space-y-1">
              <div className="text-xs text-slate-400 dark:text-slate-500 uppercase tracking-tighter">{t("card.profile.age")}</div>
              <div className="text-lg text-slate-900 dark:text-white font-light italic">{result.patientMeta.age} {t("card.profile.years")}</div>
            </div>
            <div className="space-y-1">
              <div className="text-xs text-slate-400 dark:text-slate-500 uppercase tracking-tighter">{t("card.profile.gender")}</div>
              <div className="text-lg text-slate-900 dark:text-white font-light italic capitalize">{result.patientMeta.gender}</div>
            </div>
            <div className="space-y-1">
              <div className="text-xs text-slate-400 dark:text-slate-500 uppercase tracking-tighter">{t("card.profile.smoke")}</div>
              <div className="text-lg text-slate-900 dark:text-white font-light italic">
                {result.patientMeta.smokingHistory ? `${t("card.profile.yes")} (${result.patientMeta.smokingYears} ${t("card.profile.yrs")})` : t("card.profile.no")}
              </div>
            </div>
            <div className="space-y-1">
              <div className="text-xs text-slate-400 dark:text-slate-500 uppercase tracking-tighter">{t("card.profile.family")}</div>
              <div className="text-lg text-slate-900 dark:text-white font-light italic">{result.patientMeta.familyHistory ? t("card.profile.familyYes") : t("card.profile.familyNo")}</div>
            </div>
          </div>
        </div>
      )}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 flex flex-col items-center shadow-sm transition-colors">
          <div className="relative w-36 h-36">
            <svg className="w-full h-full -rotate-90" viewBox="0 0 140 140">
              <circle cx="70" cy="70" r="60" fill="none" className="stroke-slate-200 dark:stroke-slate-800" strokeWidth="12" />
              <circle
                cx="70"
                cy="70"
                r="60"
                fill="none"
                stroke={riskColor}
                strokeWidth="12"
                strokeLinecap="round"
                strokeDasharray={circumference}
                strokeDashoffset={currentOffset}
                className="transition-[stroke-dashoffset] duration-1000 ease-out"
              />
            </svg>
            <div className="absolute inset-0 flex flex-col items-center justify-center">
              <span className="text-3xl " style={{ color: riskColor }}>
                {formatRiskScore(result.overallRiskScore || 0)}
              </span>
              <span className="text-xs text-slate-500 dark:text-slate-400 mt-1">{t("card.risk")}</span>
            </div>
          </div>
        </div>
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 flex flex-col justify-center items-center gap-4 shadow-sm transition-colors">
          <div className="text-5xl text-teal-600 dark:text-teal-400">{result.noduleCount}</div>
          <div className="text-sm text-slate-500 dark:text-slate-400">{t("card.nodules")}</div>
        </div>
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 flex flex-col justify-center items-center gap-4 shadow-sm transition-colors">
          <div className="flex gap-2">
            {result.highestRiskLabel ? (
              <span className={`px-4 py-2 rounded text-sm border font-light ${getRiskBgColor(result.highestRiskLabel.toLowerCase())}`}>
                {t(`eft.${result.highestRiskLabel.toLowerCase()}` as any)}
              </span>
            ) : (
              <span className="px-4 py-2 rounded text-sm border border-slate-200 dark:border-slate-700 text-slate-500 dark:text-slate-400 font-light">
                {t("card.none")}
              </span>
            )}
            {result.lungRadsCategory && (
              <span className="px-4 py-2 rounded text-sm border border-teal-200 dark:border-teal-800/30 bg-teal-50 dark:bg-teal-900/20 text-teal-600 dark:text-teal-400 font-medium tracking-tight">
                LR-{result.lungRadsCategory}
              </span>
            )}
          </div>
          <div className="text-sm text-slate-500 dark:text-slate-400">{t("card.high")} & {t("card.lungRads")}</div>
        </div>
      </div>
      {Array.isArray(result.findings) && result.findings.length > 0 && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors">
          <h3 className="text-lg text-slate-900 dark:text-white mb-4 italic font-light">{t("card.find")}</h3>
          <div className="space-y-3">
            {result.findings.map((finding: string, i: number) => (
              <div key={i} className="flex gap-3 items-start">
                <div className="w-6 h-6 rounded bg-teal-50 dark:bg-teal-900/30 flex items-center justify-center shrink-0 mt-0.5 border border-teal-200 dark:border-teal-800/50">
                  <span className="text-xs text-teal-700 dark:text-teal-400 ">{i + 1}</span>
                </div>
                <p className="text-sm text-slate-700 dark:text-slate-300 ">{finding}</p>
              </div>
            ))}
          </div>
        </div>
      )}
      <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors">
        <h3 className="text-lg text-slate-900 dark:text-white mb-4 italic font-light">{t("card.rec")}</h3>
        <p className="text-sm text-slate-700 dark:text-slate-300 leading-relaxed ">{result.doctorAdvice}</p>
      </div>
      {result.nodules.length > 0 && (
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors">
          <h3 className="text-lg text-slate-900 dark:text-white mb-4 italic font-light">{t("card.det")}</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/50">
                  <th className="text-left py-4 px-4">{t("card.table.id")}</th>
                  <th className="text-left py-4 px-4">{t("card.table.pos")}</th>
                  <th className="text-left py-4 px-4">{t("card.table.diam")}</th>
                  <th className="text-left py-4 px-4">{t("card.table.det")}</th>
                  <th className="text-left py-4 px-4">{t("card.table.risk")}</th>
                  <th className="text-left py-4 px-4">{t("card.table.label")}</th>
                  <th className="text-left py-4 px-4">{t("eft.label")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/50">
                {result.nodules.map((nodule: NoduleResult, i: number) => (
                  <tr key={nodule.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors">
                    <td className="py-4 px-4 text-slate-900 dark:text-slate-300 ">{i + 1}</td>
                    <td className="py-4 px-4 text-slate-700 dark:text-slate-300 font-mono text-xs whitespace-nowrap">
                      <div className="text-slate-500 dark:text-slate-400 mb-1 tracking-widest uppercase text-[9px]">{t("card.table.center")}:</div>
                      <div>({nodule.centerXMm.toFixed(1)}, {nodule.centerYMm.toFixed(1)}, {nodule.centerZMm.toFixed(1)})</div>
                      <div className="text-slate-500 dark:text-slate-400 mt-2 mb-1 tracking-widest uppercase text-[9px]">{t("card.table.bbox")}:</div>
                      <div>[{nodule.bboxX1.toFixed(1)}, {nodule.bboxY1.toFixed(1)}, {nodule.bboxZ1.toFixed(1)}]</div>
                      <div>[{nodule.bboxX2.toFixed(1)}, {nodule.bboxY2.toFixed(1)}, {nodule.bboxZ2.toFixed(1)}]</div>
                    </td>
                    <td className="py-4 px-4 text-slate-900 dark:text-slate-300 ">{nodule.diameterMm.toFixed(1)}MM</td>
                    <td className="py-4 px-4 text-slate-900 dark:text-slate-300 ">{(nodule.detectionScore * 100).toFixed(1)}%</td>
                    <td className="py-4 px-4">
                      <span className="text-slate-900 dark:text-slate-300 ">{formatRiskScore(nodule.riskScore || 0)}</span>
                    </td>
                    <td className="py-4 px-4">
                      <span className={`px-2 py-0.5 rounded text-[11px] border font-light ${getRiskBgColor(nodule.riskLabel)}`}>
                        {nodule.riskLabel ? t(`eft.${nodule.riskLabel}` as any) : t("card.none")}
                      </span>
                    </td>
                    <td className="py-4 px-4">
                      {nodule.efficientnetLabel ? (
                        <span className={`px-2 py-0.5 rounded text-[11px] border font-light ${nodule.efficientnetLabel === "cancer" ? "bg-red-50 border-red-200 text-red-700 dark:bg-red-900/20 dark:border-red-800 dark:text-red-400" :
                          nodule.efficientnetLabel === "benign" ? "bg-amber-50 border-amber-200 text-amber-700 dark:bg-amber-900/20 dark:border-amber-800 dark:text-amber-400" :
                            nodule.efficientnetLabel === "infection" ? "bg-blue-50 border-blue-200 text-blue-700 dark:bg-blue-900/20 dark:border-blue-800 dark:text-blue-400" :
                              "bg-teal-50 border-teal-200 text-teal-700 dark:bg-teal-900/20 dark:border-teal-800 dark:text-teal-400"
                          }`}>
                          {t(`eft.${nodule.efficientnetLabel}` as any)}
                        </span>
                      ) : (
                        <span className="text-[10px] text-slate-400 dark:text-slate-600 font-light lowercase">{t("pricing.ultra.title")}</span>
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  )
}