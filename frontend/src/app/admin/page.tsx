"use client";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getAdminStats, getAdminUsers } from "@/services/adminService";
import { useAuthStore } from "@/store/authStore";
import { useI18nStore } from "@/store/i18nStore";
import { formatDate } from "@/utils/formatters";
import { User, AdminStats } from "@/types";
export default function AdminPage() {
  const [stats, setStats] = useState<any>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const limit = 20;
  const router = useRouter();
  const { user, isAuthenticated, hydrate } = useAuthStore();
  const { t } = useI18nStore();
  useEffect(() => { hydrate(); }, [hydrate]);
  useEffect(() => {
    if (isAuthenticated && user?.role !== "admin") {
      router.push("/dashboard");
    }
  }, [isAuthenticated, user, router]);
  const fetchData = async () => {
    try {
      const [statsData, usersList] = await Promise.all([
        getAdminStats(),
        getAdminUsers(page, limit, search)
      ]);
      setStats(statsData);
      setUsers(usersList);
    } catch {
      router.push("/dashboard");
    } finally {
      setLoading(false);
    }
  };
  useEffect(() => {
    if (isAuthenticated && user?.role === "admin") {
      fetchData();
    }
  }, [isAuthenticated, user, page, search]);
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950 transition-colors">
        <div className="w-12 h-12 border-4 border-teal-500/30 border-t-teal-600 dark:border-teal-400/30 dark:border-t-teal-400 rounded animate-spin" />
      </div>
    );
  }
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors">
      <main className="max-w-7xl mx-auto px-6 py-8 space-y-8 animate-fade-in">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <h1 className="text-3xl text-slate-900 dark:text-white">{t("admin.title")}</h1>
            <p className="text-slate-500 dark:text-slate-400 mt-1">{t("admin.subtitle") || "Platfrom Administration And User Management."}</p>
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors text-center">
            <h3 className="text-sm text-slate-500 dark:text-slate-400 mb-2 uppercase tracking-wider">{t("admin.users")}</h3>
            <span className="text-4xl text-slate-900 dark:text-white">{stats?.totalUsers}</span>
          </div>
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors text-center">
            <h3 className="text-sm text-slate-500 dark:text-slate-400 mb-2 uppercase tracking-wider">{t("admin.scans")}</h3>
            <span className="text-4xl text-slate-900 dark:text-white">{stats?.totalScans}</span>
          </div>
        </div>
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors">
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between mb-6 gap-4">
            <h2 className="text-xl text-slate-900 dark:text-white font-medium">{t("admin.manage")}</h2>
            <div className="flex w-full md:w-auto gap-2">
              <input type="text" value={search} onChange={(e) => setSearch(e.target.value)} placeholder={t("admin.search")} className="flex-1 md:w-64 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-4 py-2 rounded text-sm outline-none focus:border-teal-500 transition-colors" />
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/50">
                  <th className="text-left py-4 px-4 font-medium">{t("admin.table.id")}</th>
                  <th className="text-left py-4 px-4 font-medium">{t("admin.table.email")}</th>
                  <th className="text-left py-4 px-4 font-medium">{t("admin.table.name")}</th>
                  <th className="text-left py-4 px-4 font-medium">{t("admin.table.role")}</th>
                  <th className="text-left py-4 px-4 font-medium">{t("admin.table.joined")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/50">
                {users.map((u) => (
                  <tr key={u.id} className="hover:bg-slate-50 dark:hover:bg-slate-800/50 transition-colors">
                    <td className="py-4 px-4 text-slate-500">{u.id}</td>
                    <td className="py-4 px-4 text-slate-900 dark:text-slate-200">{u.email}</td>
                    <td className="py-4 px-4 text-slate-900 dark:text-slate-200">{u.fullName}</td>
                    <td className="py-4 px-4">
                      <span className={`px-2 py-0.5 rounded text-[10px] ${u.role === "admin" ? "bg-indigo-100 text-indigo-700 dark:bg-indigo-500/20 dark:text-indigo-400" : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400"}`}>
                        {u.role.toUpperCase()}
                      </span>
                    </td>
                    <td className="py-4 px-4 text-slate-500 dark:text-slate-400">{formatDate(u.createdAt)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <div className="mt-8 flex justify-center gap-2">
            <button onClick={() => setPage((p) => Math.max(1, p - 1))} disabled={page === 1} className="px-4 py-2 text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded disabled:opacity-50 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors">Previous</button>
            <span className="px-4 py-2 text-sm">Page {page}</span>
            <button onClick={() => setPage((p) => p + 1)} disabled={users.length < limit} className="px-4 py-2 text-sm bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded disabled:opacity-50 hover:bg-slate-100 dark:hover:bg-slate-700 transition-colors">Next</button>
          </div>
        </div>
      </main>
    </div>
  )
}