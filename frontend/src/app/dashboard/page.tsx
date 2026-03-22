"use client";
import Link from "next/link";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getScanHistory, deleteScan } from "@/services/scanService";
import { getProfile, getUsage } from "@/services/userService";
import { User, UsageInfo, ScanSummary } from "@/types";
import { useAuthStore } from "@/store/authStore";
import { useI18nStore } from "@/store/i18nStore";
import { formatDate } from "@/utils/formatters";
export default function DashboardPage() {
  const [user, setUserData] = useState<User | null>(null);
  const [usage, setUsage] = useState<UsageInfo | null>(null);
  const [scans, setScans] = useState<ScanSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const limit = 20;
  const router = useRouter();
  const { isAuthenticated, hydrate, setUser, logout } = useAuthStore();
  const { t } = useI18nStore();
  useEffect(() => {
    hydrate();
  }, [hydrate]);
  useEffect(() => {
    const fetchData = async () => {
      try {
        const [profile, usageData, scanHistory] = await Promise.all([
          getProfile(),
          getUsage(),
          getScanHistory(page, limit, search)
        ]);
        setUserData(profile);
        setUser(profile);
        setUsage(usageData);
        setScans(scanHistory);
      } catch {
        logout();
        router.push("/login");
      } finally {
        setLoading(false);
      }
    };
    const token = typeof window !== "undefined" ? localStorage.getItem("accessToken") : null;
    if (token) {
      fetchData();
    } else if (!isAuthenticated) {
      router.push("/login");
    }
  }, [isAuthenticated, router, setUser, logout, hydrate, page, search]);
  const handleDelete = async (scanId: string) => {
    try {
      await deleteScan(scanId);
      setScans(scans.filter((s) => s.scanId !== scanId));
    } catch {}
  };
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950 transition-colors">
        <div className="w-12 h-12 border-4 border-teal-500/30 border-t-teal-600 dark:border-teal-400/30 dark:border-t-teal-400 rounded animate-spin" />
      </div>
    );
  }
  const dailyLimit = usage?.dailyLimit === 999999 ? t("dash.unlimited") : usage?.dailyLimit;
  const monthlyLimit = usage?.monthlyLimit === 999999 ? t("dash.unlimited") : usage?.monthlyLimit;
  const dailyProgress = usage && usage.dailyLimit !== 999999 ? (usage.scansUsedToday / usage.dailyLimit) * 100 : 0;
  const monthlyProgress = usage && usage.monthlyLimit !== 999999 ? (usage.scansUsedThisMonth / usage.monthlyLimit) * 100 : 0;
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors">
      <main className="max-w-7xl mx-auto px-6 py-8 space-y-8 animate-fade-in">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <h1 className="text-3xl text-slate-900 dark:text-white">{t("dash.welcome")} {user?.fullName}</h1>
            <p className="text-slate-500 dark:text-slate-400 mt-1">{t("dash.subtitle")}</p>
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors">
            <h3 className="text-sm text-slate-500 dark:text-slate-400 mb-4 uppercase tracking-wider">{t("dash.daily")}</h3>
            <div className="flex items-baseline gap-2 mb-3">
              <span className="text-3xl text-slate-900 dark:text-white">{usage?.scansUsedToday}</span>
              <span className="text-slate-500 dark:text-slate-400 ">/ {dailyLimit} {t("dash.scans").toLowerCase()}</span>
            </div>
            <div className="w-full h-2 rounded bg-slate-100 dark:bg-slate-800 overflow-hidden">
              <div className="h-full rounded bg-teal-600 dark:bg-teal-500 transition-all duration-500" style={{ width: `${Math.min(dailyProgress, 100)}%` }} />
            </div>
          </div>
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors">
            <h3 className="text-sm text-slate-500 dark:text-slate-400 mb-4 uppercase tracking-wider">{t("dash.monthly")}</h3>
            <div className="flex items-baseline gap-2 mb-3">
              <span className="text-3xl text-slate-900 dark:text-white">{usage?.scansUsedThisMonth}</span>
              <span className="text-slate-500 dark:text-slate-400 ">/ {monthlyLimit} {t("dash.scans").toLowerCase()}</span>
            </div>
            <div className="w-full h-2 rounded bg-slate-100 dark:bg-slate-800 overflow-hidden">
              <div className="h-full rounded bg-indigo-600 dark:bg-indigo-500 transition-all duration-500" style={{ width: `${Math.min(monthlyProgress, 100)}%` }} />
            </div>
          </div>
        </div>
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors">
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between mb-6 gap-4">
            <h2 className="text-xl text-slate-900 dark:text-white font-medium">{t("dash.recent")}</h2>
            <div className="flex w-full md:w-auto gap-4 items-center">
              <input 
                type="text" 
                value={search} 
                onChange={(e) => { setSearch(e.target.value); setPage(1); }} 
                placeholder={t("admin.search") || "Search Scans..."} 
                className="flex-1 md:w-64 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-4 py-2 rounded text-sm outline-none focus:border-teal-500 transition-colors"
              />
              <Link href="/upload" className="text-teal-600 dark:text-teal-400 text-sm hover:underline transition-colors whitespace-nowrap">{t("dash.viewAll")}</Link>
            </div>
          </div>
          {scans.length === 0 ? (
            <div className="text-center py-12">
              <div className="w-16 h-16 rounded bg-slate-50 dark:bg-slate-800 flex items-center justify-center mx-auto mb-4 border border-slate-200 dark:border-slate-700">
                <svg className="w-8 h-8 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                  <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 13h6m-3-3v6m5 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z" />
                </svg>
              </div>
              <p className="text-slate-500 dark:text-slate-400 ">{t("dash.noScans")}</p>
              <Link href="/upload" className="text-teal-600 dark:text-teal-400 text-sm mt-2 inline-block hover:underline ">{t("dash.uploadFirst")}</Link>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/50">
                    <th className="text-left py-4 px-4 ">{t("dash.table.file")}</th>
                    <th className="text-left py-4 px-4 ">{t("dash.table.date")}</th>
                    <th className="text-left py-4 px-4 ">{t("dash.table.status")}</th>
                    <th className="text-left py-4 px-4 ">{t("dash.table.nodules")}</th>
                    <th className="text-left py-4 px-4 ">{t("dash.table.risk")}</th>
                    <th className="text-left py-4 px-4 ">{t("dash.table.actions")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/50">
                  {scans.map((scan) => (
                    <tr key={scan.scanId} className="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors">
                      <td className="py-4 px-4 text-slate-900 dark:text-slate-200 ">{scan.originalFilename}</td>
                      <td className="py-4 px-4 text-slate-500 dark:text-slate-400">{formatDate(scan.createdAt)}</td>
                      <td className="py-4 px-4">
                        <span className={`px-2.5 py-1 rounded text-xs ${
                          scan.status === "done" ? "bg-emerald-100 text-emerald-700 dark:bg-emerald-500/20 dark:text-emerald-400" :
                          scan.status === "processing" ? "bg-amber-100 text-amber-700 dark:bg-amber-500/20 dark:text-amber-400" :
                          scan.status === "failed" ? "bg-red-100 text-red-700 dark:bg-red-500/20 dark:text-red-400" :
                          "bg-slate-100 text-slate-700 dark:bg-slate-500/20 dark:text-slate-400"
                        }`}>
                          {scan.status.toUpperCase()}
                        </span>
                      </td>
                      <td className="py-4 px-4 text-slate-900 dark:text-slate-300 ">{scan.noduleCount ?? "—"}</td>
                      <td className="py-4 px-4">
                        {scan.highestRiskLabel ? (
                          <span className="px-2.5 py-1 rounded text-xs bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300 border border-slate-200 dark:border-slate-700">
                            {scan.highestRiskLabel.toUpperCase()}
                          </span>
                        ) : "—"}
                      </td>
                      <td className="py-4 px-4">
                        <div className="flex gap-4">
                          {scan.status === "done" && (
                            <Link href={`/result/${scan.scanId}`} className="text-teal-600 dark:text-teal-400 hover:text-teal-700 dark:hover:text-teal-300 text-sm transition-colors">{t("dash.action.view")}</Link>
                          )}
                          <button onClick={() => handleDelete(scan.scanId)} className="text-red-500 hover:text-red-600 dark:text-red-400 dark:hover:text-red-300 text-sm transition-colors">{t("dash.action.del")}</button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {scans.length > 0 && (
            <div className="mt-8 flex justify-center gap-2">
              <button 
                onClick={() => setPage((p) => Math.max(1, p - 1))} 
                disabled={page === 1} 
                className="px-4 py-2 text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded disabled:opacity-50 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors"
              >
                Previous
              </button>
              <span className="px-4 py-2 text-sm">Page {page}</span>
              <button 
                onClick={() => setPage((p) => p + 1)} 
                disabled={scans.length < limit} 
                className="px-4 py-2 text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded disabled:opacity-50 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors"
              >
                Next
              </button>
            </div>
          )}
        </div>
      </main>
    </div>
  )
}