"use client";
import Link from "next/link";
import { FileText, Calendar, User as UserIcon, CheckCircle, Activity, MoreVertical, Trash2, Eye, Settings, ChevronLeft, ChevronRight, ChevronsLeft, ChevronsRight, Search, AlertCircle, X, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getScanHistory, deleteScan } from "@/services/scanService";
import { getProfile, getUsage } from "@/services/userService";
import { User, UsageInfo, ScanSummary } from "@/types";
import { useAuthStore } from "@/store/authStore";
import { useI18nStore } from "@/store/i18nStore";
import { formatDate } from "@/utils/formatters";
import apiClient from "@/services/apiClient";
export default function DashboardPage() {
  const [user, setUserData] = useState<User | null>(null);
  const [usage, setUsage] = useState<UsageInfo | null>(null);
  const [scans, setScans] = useState<ScanSummary[]>([]);
  const [totalScans, setTotalScans] = useState(0);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [deleteModal, setDeleteModal] = useState<{ open: boolean; scanId: string | null }>({ open: false, scanId: null });
  const [isDeleting, setIsDeleting] = useState(false);
  const limit = 10;
  const router = useRouter();
  const { setUser, logout, hydrate } = useAuthStore();
  const { t } = useI18nStore();
  useEffect(() => {
    const checkPayment = async () => {
      const params = new URLSearchParams(window.location.search);
      const status = params.get("status");
      const code = params.get("orderCode");
      if (status === "PAID" && code) {
        try {
          const res = await apiClient.get(`/payment/sync/${code}`);
          if (res.data.status === "updated") { hydrate(); }
        } catch { }
      }
    };
    checkPayment();
    const fetchData = async () => {
      try {
        const [profile, usageData, historyRes] = await Promise.all([
          getProfile(),
          getUsage(),
          getScanHistory(page, limit, search)
        ]);
        setUserData(profile);
        setUser(profile);
        setUsage(usageData);
        setScans(historyRes.scans);
        setTotalScans(historyRes.total);
      } catch {
        logout();
        router.push("/login");
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [page, search, setUser, logout, router, hydrate]);
  const handleConfirmDelete = async () => {
    if (!deleteModal.scanId) return;
    setIsDeleting(true);
    try {
      await deleteScan(deleteModal.scanId);
      setScans(scans.filter((s) => s.scanId !== deleteModal.scanId));
      setDeleteModal({ open: false, scanId: null });
    } catch { } finally {
      setIsDeleting(false);
    }
  };
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950 transition-colors">
        <div className="w-12 h-12 border-4 border-teal-500/30 border-t-teal-600 dark:border-teal-400/30 dark:border-t-teal-400 rounded-full animate-spin" />
      </div>
    );
  }
  const lastPage = Math.ceil(totalScans / limit) || 1;
  const dailyLimit = usage?.dailyLimit === 999999 ? t("dash.unlimited") : usage?.dailyLimit;
  const monthlyLimit = usage?.monthlyLimit === 999999 ? t("dash.unlimited") : usage?.monthlyLimit;
  const dailyProgress = usage && usage.dailyLimit !== 999999 ? (usage.scansUsedToday / usage.dailyLimit) * 100 : 0;
  const monthlyProgress = usage && usage.monthlyLimit !== 999999 ? (usage.scansUsedThisMonth / usage.monthlyLimit) * 100 : 0;
  const btnBase = "flex items-center justify-center border transition-all cursor-pointer rounded text-sm disabled:opacity-50";
  const btnOutline = `${btnBase} border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:border-teal-500/50 hover:bg-teal-500/10`;
  const btnGhost = `${btnBase} border-transparent text-slate-400 hover:text-teal-600 dark:hover:text-teal-400 hover:bg-teal-50 dark:hover:bg-teal-900/20`;
  const btnRed = `${btnBase} border-transparent text-slate-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20`;
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors">
      <main className="max-w-7xl mx-auto px-6 py-8 space-y-8 animate-fade-in">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <h1 className="text-3xl text-slate-900 dark:text-white font-light tracking-tight italic">{t("dash.welcome")} {user?.fullName}</h1>
            <p className="text-slate-500 dark:text-slate-400 mt-1 font-light">{t("dash.subtitle")}</p>
          </div>
          <Link href="/settings" className={`${btnOutline} px-6 py-2.5 gap-2`}>
            <Settings className="w-4 h-4" />
            {t("nav.settings")}
          </Link>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors group hover:border-teal-500/30">
            <h3 className="text-sm text-slate-500 dark:text-slate-400 mb-4 flex items-center gap-2">
              <Activity className="w-4 h-4 text-teal-500" />
              {t("dash.daily")}
            </h3>
            <div className="flex items-baseline gap-2 mb-3">
              <span className="text-3xl text-slate-900 dark:text-white font-light">{usage?.scansUsedToday}</span>
              <span className="text-slate-500 dark:text-slate-400 text-sm font-light">/ {dailyLimit} {t("dash.scans")}</span>
            </div>
            <div className="w-full h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
              <div className="h-full rounded-full bg-teal-500 transition-all duration-1000 ease-out shadow-[0_0_8px_rgba(20,184,166,0.5)]" style={{ width: `${Math.min(dailyProgress, 100)}%` }} />
            </div>
          </div>
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors group hover:border-teal-500/30">
            <h3 className="text-sm text-slate-500 dark:text-slate-400 mb-4 flex items-center gap-2">
              <Activity className="w-4 h-4 text-indigo-500" />
              {t("dash.monthly")}
            </h3>
            <div className="flex items-baseline gap-2 mb-3">
              <span className="text-3xl text-slate-900 dark:text-white font-light">{usage?.scansUsedThisMonth}</span>
              <span className="text-slate-500 dark:text-slate-400 text-sm font-light">/ {monthlyLimit} {t("dash.scans")}</span>
            </div>
            <div className="w-full h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
              <div className="h-full rounded-full bg-indigo-500 transition-all duration-1000 ease-out shadow-[0_0_8px_rgba(99,102,241,0.5)]" style={{ width: `${Math.min(monthlyProgress, 100)}%` }} />
            </div>
          </div>
        </div>
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors">
          <div className="flex flex-col lg:flex-row items-start lg:items-center justify-between mb-8 gap-4">
            <h2 className="text-xl text-slate-900 dark:text-white font-medium flex items-center gap-2">
              <FileText className="w-5 h-5 text-teal-500" />
              {t("dash.recent")}
            </h2>
            <div className="flex w-full lg:w-auto gap-4 items-center">
              <div className="relative flex-1 lg:w-72">
                <Search className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                <input type="text" value={search} onChange={(e) => { setSearch(e.target.value); setPage(1); }} placeholder={t("admin.search") || "Search Scans..."} className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 pl-10 pr-4 py-2 rounded text-sm outline-none focus:border-teal-500 transition-all shadow-inner" />
              </div>
              <Link href="/upload" className={`${btnOutline} px-6 py-2 whitespace-nowrap`}>
                {t("nav.newScan")}
              </Link>
            </div>
          </div>
          {scans.length === 0 ? (
            <div className="text-center py-24 bg-slate-50/50 dark:bg-slate-900/50 rounded border border-dashed border-slate-200 dark:border-slate-800">
              <div className="w-20 h-20 rounded-full bg-white dark:bg-slate-900 flex items-center justify-center mx-auto mb-6 border border-slate-100 dark:border-slate-800 shadow-sm">
                <FileText className="w-10 h-10 text-slate-200 dark:text-slate-700" strokeWidth={1} />
              </div>
              <p className="text-slate-500 dark:text-slate-400 font-light text-lg">{t("dash.noScans")}</p>
              <Link href="/upload" className="text-teal-600 dark:text-teal-400 text-sm mt-3 inline-block hover:underline">{t("dash.uploadFirst")}</Link>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm">
                <thead>
                  <tr className="text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/50">
                    <th className="text-left py-5 px-6 font-medium"><div className="flex items-center gap-2"><FileText className="w-4 h-4 text-slate-400" />{t("dash.table.file")}</div></th>
                    <th className="text-left py-5 px-6 font-medium"><div className="flex items-center gap-2"><UserIcon className="w-4 h-4 text-slate-400" />{t("dash.table.patient")}</div></th>
                    <th className="text-left py-5 px-6 font-medium"><div className="flex items-center gap-2"><Calendar className="w-4 h-4 text-slate-400" />{t("dash.table.date")}</div></th>
                    <th className="text-left py-5 px-6 font-medium"><div className="flex items-center gap-2"><CheckCircle className="w-4 h-4 text-slate-400" />{t("dash.table.status")}</div></th>
                    <th className="text-center py-5 px-6 font-medium"><div className="flex items-center justify-center gap-2"><Activity className="w-4 h-4 text-slate-400" />{t("dash.table.nodules")}</div></th>
                    <th className="text-left py-5 px-6 font-medium"><div className="flex items-center gap-2"><AlertCircle className="w-4 h-4 text-slate-400" />{t("dash.table.risk")}</div></th>
                    <th className="text-right py-5 px-6 font-medium">{t("dash.table.actions")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/50">
                  {scans.map((scan) => (
                    <tr key={scan.scanId} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/50 transition-colors group">
                      <td className="py-5 px-6 text-slate-900 dark:text-slate-200 font-medium truncate max-w-[200px]">{scan.originalFilename}</td>
                      <td className="py-5 px-6 font-light"><span className="text-slate-700 dark:text-slate-300 font-medium">{scan.patientName || "—"}</span></td>
                      <td className="py-5 px-6 text-slate-500 dark:text-slate-400 font-light">{formatDate(scan.createdAt)}</td>
                      <td className="py-5 px-6"><span className={`px-2.5 py-1 rounded text-[10px] font-medium tracking-wide uppercase ${scan.status === "done" ? "bg-emerald-50 text-emerald-600 border border-emerald-100 dark:bg-emerald-500/10 dark:text-emerald-400 dark:border-emerald-500/20" : scan.status === "processing" ? "bg-amber-50 text-amber-600 border border-amber-100 dark:bg-amber-500/10 dark:text-amber-400 dark:border-amber-500/20 animate-pulse" : scan.status === "failed" ? "bg-red-50 text-red-600 border border-red-100 dark:bg-red-500/10 dark:text-red-400 dark:border-red-500/20" : "bg-slate-50 text-slate-600 border border-slate-100 dark:bg-slate-800 dark:text-slate-400 dark:border-slate-700"}`}>{t(`res.${scan.status}` as any) || scan.status}</span></td>
                      <td className="py-5 px-6 text-center"><span className="text-slate-900 dark:text-slate-300 font-light text-lg">{scan.noduleCount ?? "—"}</span></td>
                      <td className="py-5 px-6">{scan.highestRiskLabel ? (<span className={`px-2.5 py-1 rounded text-[10px] font-medium border uppercase tracking-wider ${["high", "malignant", "cancer"].includes(scan.highestRiskLabel.toLowerCase()) ? "bg-red-50 text-red-600 border-red-100 dark:bg-red-500/10 dark:text-red-400 dark:border-red-500/20" : ["medium", "suspicious"].includes(scan.highestRiskLabel.toLowerCase()) ? "bg-amber-50 text-amber-600 border-amber-100 dark:bg-amber-500/10 dark:text-amber-400 dark:border-amber-500/20" : "bg-emerald-50 text-emerald-600 border-emerald-100 dark:bg-emerald-500/10 dark:text-emerald-400 dark:border-emerald-500/20"}`}>{t(`eft.${scan.highestRiskLabel.toLowerCase()}` as any)}</span>) : "—"}</td>
                      <td className="py-5 px-6 text-right">
                        <div className="flex items-center justify-end gap-1">
                          <div className="flex items-center gap-1 opacity-0 group-hover:opacity-100 transition-all duration-200 translate-x-2 group-hover:translate-x-0">
                            {scan.status === "done" && (<Link href={`/result/${scan.scanId}`} className={`${btnGhost} p-2 text-teal-600 dark:text-teal-400`} title={t("dash.action.view")}><Eye className="w-4 h-4" /></Link>)}
                            <button onClick={() => setDeleteModal({ open: true, scanId: scan.scanId })} className={`${btnRed} p-2`} title={t("dash.action.del")}><Trash2 className="w-4 h-4" /></button>
                          </div>
                          <MoreVertical className="w-4 h-4 text-slate-300 dark:text-slate-700 shrink-0" />
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
          {lastPage > 1 && (
            <div className="mt-8 flex justify-center items-center gap-2 text-slate-500">
              <button onClick={() => setPage(1)} disabled={page === 1} className={`${btnOutline} p-2`}><ChevronsLeft className="w-4 h-4" /></button>
              <button onClick={() => setPage(page - 1)} disabled={page === 1} className={`${btnOutline} p-2`}><ChevronLeft className="w-4 h-4" /></button>
              <span className="px-5 py-1.5 text-sm bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded font-medium text-slate-700 dark:text-slate-300">{page} / {lastPage}</span>
              <button onClick={() => setPage(page + 1)} disabled={page === lastPage} className={`${btnOutline} p-2`}><ChevronRight className="w-4 h-4" /></button>
              <button onClick={() => setPage(lastPage)} disabled={page === lastPage} className={`${btnOutline} p-2`}><ChevronsRight className="w-4 h-4" /></button>
            </div>
          )}
        </div>
      </main>
      {deleteModal.open && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in shadow-2xl">
          <div className="bg-white dark:bg-slate-900 w-full max-w-md rounded shadow-2xl overflow-hidden border border-slate-200 dark:border-slate-800 animate-scale-in">
            <div className="p-6 border-b border-slate-100 dark:border-slate-800 flex justify-between items-center bg-slate-50/50 dark:bg-slate-900/50">
              <h3 className="text-xl text-slate-900 dark:text-white font-light flex items-center gap-2"><Trash2 className="w-5 h-5 text-red-500" />{t("dash.del.title")}</h3>
              <button onClick={() => setDeleteModal({ open: false, scanId: null })} className="p-2 hover:bg-slate-200 dark:hover:bg-slate-800 rounded transition-colors text-slate-500 hover:rotate-90 duration-200 cursor-pointer"><X className="w-5 h-5" /></button>
            </div>
            <div className="p-8 text-center space-y-6">
              <div className="w-16 h-16 rounded-full bg-red-50 dark:bg-red-500/10 flex items-center justify-center mx-auto border border-red-100 dark:border-red-500/20"><AlertCircle className="w-8 h-8 text-red-500" /></div>
              <p className="text-slate-600 dark:text-slate-300 font-light">{t("dash.del.desc")}</p>
              <div className="pt-4">
                <button onClick={handleConfirmDelete} disabled={isDeleting} className={`${btnRed} w-full py-3.5 font-normal shadow-lg gap-2 cursor-pointer`}>
                  {isDeleting ? <Loader2 className="w-4 h-4 animate-spin" /> : <Trash2 className="w-4 h-4" />}
                  {isDeleting ? t("admin.plans.saving") : t("dash.del.btn")}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}