"use client";
import { ChevronsLeft, ChevronLeft, ChevronRight, ChevronsRight, Plus, Pencil, Trash2, X } from "lucide-react";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getAdminStats, getAdminUsers, getAdminPlans, updateAdminPlan, deleteAdminUser, createAdminUser, updateAdminUser } from "@/services/adminService";
import { useAuthStore } from "@/store/authStore";
import { useI18nStore } from "@/store/i18nStore";
import { formatDate } from "@/utils/formatters";
import { User, Plan } from "@/types";
export default function AdminPage() {
  const [stats, setStats] = useState<any>(null);
  const [users, setUsers] = useState<User[]>([]);
  const [plans, setPlans] = useState<Plan[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [page, setPage] = useState(1);
  const [editingPlan, setEditingPlan] = useState<Plan | null>(null);
  const [userModal, setUserModal] = useState<{ open: boolean, user: User | null }>({ open: false, user: null });
  const [userForm, setUserForm] = useState({ id: "", email: "", fullName: "", password: "", role: "user", subscriptionPlan: "", createdAt: new Date().toISOString() });
  const [saving, setSaving] = useState(false);
  const limit = 20;
  const router = useRouter();
  const { user, isAuthenticated } = useAuthStore();
  const { t, lang } = useI18nStore();
  const defaultPlanId = plans.find(p => p.isDefault)?.planId || (plans.length > 0 ? plans[0].planId : "");
  useEffect(() => {
    const fetchData = async () => {
      try {
        const [statsData, usersList, plansList] = await Promise.all([
          getAdminStats(),
          getAdminUsers(page, limit, search),
          getAdminPlans()
        ]);
        setStats(statsData);
        setUsers(usersList);
        setPlans([...plansList].sort((a, b) => (a.sortOrder || 0) - (b.sortOrder || 0)));
        setLoading(false);
      } catch {
        router.push("/dashboard");
      }
    };
    if (isAuthenticated && user?.role === "admin") {
      fetchData();
    }
  }, [isAuthenticated, user, page, search, router]);
  useEffect(() => {
    if (!userForm.subscriptionPlan && plans.length > 0) {
      setUserForm(prev => ({ ...prev, subscriptionPlan: defaultPlanId }));
    }
  }, [plans, defaultPlanId, userForm.subscriptionPlan]);
  const savePlan = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!editingPlan) return;
    setSaving(true);
    try {
      const updated = await updateAdminPlan(editingPlan.planId, editingPlan);
      setPlans((prev) => prev.map((p) => p.planId === editingPlan.planId ? updated : p).sort((a, b) => (a.sortOrder || 0) - (b.sortOrder || 0)));
      setEditingPlan(null);
    } catch {
      alert(t("admin.plans.saveFail"));
    } finally {
      setSaving(false);
    }
  };
  const openUserModal = (u: User | null = null) => {
    setUserModal({ open: true, user: u });
    if (u) {
      setUserForm({ id: u.id, email: u.email, fullName: u.fullName, password: "", role: u.role, subscriptionPlan: u.subscriptionPlan || defaultPlanId, createdAt: u.createdAt });
    } else {
      setUserForm({ id: "", email: "", fullName: "", password: "", role: "user", subscriptionPlan: defaultPlanId, createdAt: new Date().toISOString() });
    }
  };
  const saveUser = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    try {
      if (userModal.user) {
        const updated = await updateAdminUser(userModal.user.id, userForm);
        setUsers((prev) => prev.map((u) => u.id === userModal.user!.id ? { ...u, ...updated } : u));
      } else {
        const { id, ...createData } = userForm;
        const newUser = await createAdminUser(createData);
        setUsers((prev) => [newUser, ...prev]);
        setStats((s: any) => ({ ...s, totalUsers: (s?.totalUsers || 0) + 1 }));
      }
      setUserModal({ open: false, user: null });
    } catch (err: any) {
      alert(err.response?.data?.detail || t("admin.users.actionFail"));
    } finally {
      setSaving(false);
    }
  };
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950 transition-colors">
        <div className="w-12 h-12 border border-teal-500/30 border-t-teal-600 dark:border-teal-400/30 dark:border-t-teal-400 rounded-full animate-spin" />
      </div>
    )
  }
  const lastPage = Math.ceil((stats?.totalUsers || 0) / limit);
  const btnBase = "flex items-center justify-center border transition-all cursor-pointer rounded text-sm disabled:opacity-50";
  const btnOutline = `${btnBase} border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:border-teal-500/50 hover:bg-teal-500/10`;
  const btnGhost = `${btnBase} border-transparent text-slate-400 hover:text-teal-600 dark:hover:text-teal-400 hover:bg-teal-50 dark:hover:bg-teal-900/20`;
  const btnRed = `${btnBase} border-transparent text-slate-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20`;
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors text-slate-900 dark:text-slate-100">
      <main className="max-w-7xl mx-auto px-6 py-8 space-y-8 animate-fade-in">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
          <div>
            <h1 className="text-3xl">{t("admin.title")}</h1>
            <p className="text-slate-500 dark:text-slate-400 mt-1">{t("admin.subtitle")}</p>
          </div>
        </div>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors text-center group hover:border-teal-500/30">
            <h3 className="text-sm text-slate-500 dark:text-slate-400 mb-2">{t("admin.users")}</h3>
            <span className="text-4xl">{stats?.totalUsers}</span>
          </div>
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors text-center group hover:border-teal-500/30">
            <h3 className="text-sm text-slate-500 dark:text-slate-400 mb-2">{t("admin.scans")}</h3>
            <span className="text-4xl">{stats?.totalScans}</span>
          </div>
        </div>
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors">
          <div className="mb-6">
            <h2 className="text-xl">{t("admin.plans")}</h2>
            <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">{t("admin.plans.subtitle")}</p>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead>
                <tr className="text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/50 text-left">
                  <th className="py-4 px-4">{t("admin.plans.name")}</th>
                  <th className="py-4 px-4">{t("admin.plans.price")}</th>
                  <th className="py-4 px-4">{t("admin.plans.limit")}</th>
                  <th className="py-4 px-4">{t("admin.plans.active")}</th>
                  <th className="text-right py-4 px-4">{t("admin.plans.actions")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/50">
                {plans.map((plan) => (
                  <tr key={plan.planId} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/50 transition-colors group">
                    <td className="py-4 px-4 text-teal-600 dark:text-teal-400">{lang === "vi" ? plan.nameVi : plan.nameEn}</td>
                    <td className="py-4 px-4">
                      {plan.priceVnd === 0 ? t("admin.plans.free") : plan.priceVnd < 0 ? t("admin.plans.unlimited") : `${plan.priceVnd.toLocaleString()} ${t("pricing.vnd")}`}
                    </td>
                    <td className="py-4 px-4">{plan.dailyScanLimit >= 999999 ? t("admin.plans.unlimited") : plan.dailyScanLimit}</td>
                    <td className="py-4 px-4">
                      <span className={`px-2 py-0.5 rounded text-[10px] ${plan.isActive ? "bg-teal-100 text-teal-700 dark:bg-teal-500/20 dark:text-teal-400" : "bg-slate-100 text-slate-500 dark:bg-slate-800 dark:text-slate-500"}`}>
                        {plan.isActive ? t("admin.plans.active") : t("admin.plans.inactive")}
                      </span>
                    </td>
                    <td className="py-4 px-4 text-right">
                      <button onClick={() => setEditingPlan({ ...plan })} className={`${btnGhost} p-2 ml-auto`}>
                        <Pencil className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
        <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors">
          <div className="flex flex-col md:flex-row items-start md:items-center justify-between mb-6 gap-4">
            <div>
              <h2 className="text-xl">{t("admin.manage")}</h2>
              <p className="text-slate-500 dark:text-slate-400 text-sm mt-1">{t("admin.users.subtitle")}</p>
            </div>
            <div className="flex w-full md:w-auto gap-3">
              <input type="text" value={search} onChange={(e) => setSearch(e.target.value)} placeholder={t("admin.search")} className="flex-1 md:w-64 bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-4 py-2 rounded text-sm outline-none focus:border-teal-500 transition-all shadow-inner" />
              <button onClick={() => openUserModal()} className={`${btnOutline} px-4 py-2 gap-2 whitespace-nowrap`}>
                <Plus className="w-4 h-4" />
                {t("admin.users.add")}
              </button>
            </div>
          </div>
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead>
                <tr className="text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/50">
                  <th className="py-4 px-4">{t("admin.table.id")}</th>
                  <th className="py-4 px-4">{t("admin.table.user")}</th>
                  <th className="py-4 px-4">{t("admin.table.role")}</th>
                  <th className="py-4 px-4">{t("admin.plans.planId")}</th>
                  <th className="py-4 px-4">{t("admin.table.joined")}</th>
                  <th className="py-4 px-4 text-right">{t("dash.table.actions")}</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800/50">
                {users.map((u) => {
                  const plan = plans.find(p => p.planId === u.subscriptionPlan);
                  return (
                    <tr key={u.id} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/50 transition-colors group">
                      <td className="py-4 px-4 text-slate-500">{u.id}</td>
                      <td className="py-4 px-4">
                        <div className="flex flex-col">
                          <span>{u.fullName}</span>
                          <span className="text-slate-500 dark:text-slate-400 text-xs">{u.email}</span>
                        </div>
                      </td>
                      <td className="py-4 px-4">
                        <span className={`px-2 py-0.5 rounded text-[10px] ${u.role === "admin" ? "bg-indigo-100 text-indigo-700 dark:bg-indigo-500/20 dark:text-indigo-400" : "bg-slate-100 text-slate-600 dark:bg-slate-800 dark:text-slate-400"}`}>
                          {t(`admin.role.${u.role}`)}
                        </span>
                      </td>
                      <td className="py-4 px-4">
                        <span className="text-slate-600 dark:text-slate-300">{plan ? (lang === "vi" ? plan.nameVi : plan.nameEn) : u.subscriptionPlan}</span>
                      </td>
                      <td className="py-4 px-4 text-slate-500 dark:text-slate-400">{formatDate(u.createdAt)}</td>
                      <td className="py-4 px-4 text-right">
                        <div className="flex items-center justify-end gap-1">
                          <button onClick={() => openUserModal(u)} className={`${btnGhost} p-2`}>
                            <Pencil className="w-4 h-4" />
                          </button>
                          {u.role !== "admin" && (
                            <button onClick={async () => { if (confirm(t("plan.delConfirm"))) { try { await deleteAdminUser(u.id); setUsers(users.filter(x => x.id !== u.id)); } catch { } } }} className={`${btnRed} p-2`}>
                              <Trash2 className="w-4 h-4" />
                            </button>
                          )}
                        </div>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {lastPage > 1 && (
            <div className="mt-8 flex justify-center items-center gap-2">
              <button onClick={() => setPage(1)} disabled={page === 1} className={`${btnOutline} p-2`}>
                <ChevronsLeft className="w-4 h-4" />
              </button>
              <button onClick={() => setPage(page - 1)} disabled={page === 1} className={`${btnOutline} p-2`}>
                <ChevronLeft className="w-4 h-4" />
              </button>
              <span className="px-4 text-sm text-slate-700 dark:text-slate-300">{page} / {lastPage}</span>
              <button onClick={() => setPage(page + 1)} disabled={page === lastPage} className={`${btnOutline} p-2`}>
                <ChevronRight className="w-4 h-4" />
              </button>
              <button onClick={() => setPage(lastPage)} disabled={page === lastPage} className={`${btnOutline} p-2`}>
                <ChevronsRight className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>
      </main>
      {editingPlan && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in shadow-2xl">
          <div className="bg-white dark:bg-slate-900 w-full max-w-md rounded shadow-2xl overflow-hidden border border-slate-200 dark:border-slate-800 scale-in scale-100 opacity-100">
            <div className="p-6 border-b border-slate-100 dark:border-slate-800 flex justify-between items-center bg-slate-50/50 dark:bg-slate-900/50">
              <h3 className="text-xl text-slate-900 dark:text-white">{t("admin.plans.edit")}</h3>
              <button onClick={() => setEditingPlan(null)} className="p-2 hover:bg-slate-200 dark:hover:bg-slate-800 rounded transition-colors cursor-pointer text-slate-500 hover:rotate-90 duration-200"><X className="w-5 h-5" /></button>
            </div>
            <form onSubmit={savePlan} className="p-6 space-y-4 max-h-[70vh] overflow-y-auto custom-scrollbar">
              <div className="group">
                <label className="block text-xs text-slate-500 dark:text-slate-400 mb-2 px-1">{t("admin.plans.name")}</label>
                <input type="text" required value={lang === "vi" ? editingPlan.nameVi : editingPlan.nameEn} onChange={(e) => lang === "vi" ? setEditingPlan({ ...editingPlan, nameVi: e.target.value }) : setEditingPlan({ ...editingPlan, nameEn: e.target.value })} className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 text-sm outline-none focus:border-teal-500 transition-all text-slate-900 dark:text-white shadow-inner" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs text-slate-500 dark:text-slate-400 mb-2 px-1">{t("admin.plans.price")}</label>
                  <input type="number" required value={editingPlan.priceVnd} onChange={(e) => setEditingPlan({ ...editingPlan, priceVnd: parseInt(e.target.value) || 0 })} className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 text-sm outline-none focus:border-teal-500 transition-all text-slate-900 dark:text-white shadow-inner" />
                </div>
                <div>
                  <label className="block text-xs text-slate-500 dark:text-slate-400 mb-2 px-1">{t("admin.plans.limit")}</label>
                  <input type="number" required value={editingPlan.dailyScanLimit} onChange={(e) => setEditingPlan({ ...editingPlan, dailyScanLimit: parseInt(e.target.value) || 0 })} className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 text-sm outline-none focus:border-teal-500 transition-all text-slate-900 dark:text-white shadow-inner" />
                </div>
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs text-slate-500 dark:text-slate-400 mb-2 px-1">Sort Order</label>
                  <input type="number" value={editingPlan.sortOrder || 0} onChange={(e) => setEditingPlan({ ...editingPlan, sortOrder: parseInt(e.target.value) || 0 })} className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 text-sm outline-none focus:border-teal-500 transition-all text-slate-900 dark:text-white shadow-inner" />
                </div>
                <div className="flex items-center pt-6">
                   <div className="flex items-center gap-3 w-full p-3 bg-slate-50 dark:bg-slate-800/50 rounded border border-slate-100 dark:border-slate-800 group cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors text-xs">
                    <input type="checkbox" id="plan-default" checked={editingPlan.isDefault} onChange={(e) => setEditingPlan({ ...editingPlan, isDefault: e.target.checked })} className="w-4 h-4 accent-teal-600 rounded cursor-pointer" />
                    <label htmlFor="plan-default" className="text-slate-700 dark:text-slate-200 cursor-pointer select-none">Is Default</label>
                  </div>
                </div>
              </div>
              <div>
                <label className="block text-xs text-slate-500 dark:text-slate-400 mb-2 px-1">Features (Comma separated)</label>
                <input type="text" value={editingPlan.features?.join(", ") || ""} onChange={(e) => setEditingPlan({ ...editingPlan, features: e.target.value.split(",").map(t => t.trim()).filter(Boolean) })} className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 text-sm outline-none focus:border-teal-500 transition-all text-slate-900 dark:text-white shadow-inner" />
              </div>
              <div className="flex items-center gap-3 p-4 bg-slate-50 dark:bg-slate-800/50 rounded border border-slate-100 dark:border-slate-800 group cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors text-sm">
                <input type="checkbox" id="plan-active" checked={editingPlan.isActive} onChange={(e) => setEditingPlan({ ...editingPlan, isActive: e.target.checked })} className="w-5 h-5 accent-teal-600 rounded cursor-pointer" />
                <label htmlFor="plan-active" className="text-slate-700 dark:text-slate-200 cursor-pointer select-none">{t("admin.plans.active")}</label>
              </div>
              <div className="flex gap-3 pt-2">
                <button type="button" onClick={() => setEditingPlan(null)} className={`${btnOutline} flex-1 py-3`}>{t("admin.plans.cancel")}</button>
                <button type="submit" disabled={saving} className={`${btnOutline} flex-1 py-3`}>{saving ? t("admin.plans.saving") : t("admin.plans.save")}</button>
              </div>
            </form>
          </div>
        </div>
      )}
      {userModal.open && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in shadow-2xl">
          <div className="bg-white dark:bg-slate-900 w-full max-md rounded shadow-2xl overflow-hidden border border-slate-200 dark:border-slate-800 scale-in scale-100 opacity-100">
            <div className="p-6 border-b border-slate-100 dark:border-slate-800 flex justify-between items-center bg-slate-50/50 dark:bg-slate-900/50">
              <h3 className="text-xl text-slate-900 dark:text-white">{userModal.user ? t("admin.users.edit") : t("admin.users.add")}</h3>
              <button onClick={() => setUserModal({ open: false, user: null })} className="p-2 hover:bg-slate-200 dark:hover:bg-slate-800 rounded transition-colors cursor-pointer text-slate-500 hover:rotate-90 duration-200"><X className="w-5 h-5" /></button>
            </div>
            <form onSubmit={saveUser} className="p-6 space-y-4">
              <div>
                <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1.5 px-1">{t("admin.table.email")}</label>
                <input type="email" required value={userForm.email} onChange={(e) => setUserForm({ ...userForm, email: e.target.value })} className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 text-sm outline-none focus:border-teal-500 transition-all text-slate-900 dark:text-white" />
              </div>
              <div>
                <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1.5 px-1">{t("admin.table.name")}</label>
                <input type="text" required value={userForm.fullName} onChange={(e) => setUserForm({ ...userForm, fullName: e.target.value })} className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 text-sm outline-none focus:border-teal-500 transition-all text-slate-900 dark:text-white" />
              </div>
              <div>
                <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1.5 px-1">{t("auth.password")} {userModal.user && <span className="text-[10px] opacity-70">({t("admin.users.leaveBlank")})</span>}</label>
                <input type="password" required={!userModal.user} value={userForm.password} onChange={(e) => setUserForm({ ...userForm, password: e.target.value })} className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 text-sm outline-none focus:border-teal-500 transition-all text-slate-900 dark:text-white" />
              </div>
              <div className="grid grid-cols-2 gap-4">
                <div>
                  <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1.5 px-1">{t("admin.table.role")}</label>
                  <select value={userForm.role} onChange={(e) => setUserForm({ ...userForm, role: e.target.value })} className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 text-sm outline-none focus:border-teal-500 transition-all text-slate-900 dark:text-white appearance-none cursor-pointer">
                    <option value="user">{t("admin.role.user")}</option>
                    <option value="admin">{t("admin.role.admin")}</option>
                  </select>
                </div>
                <div>
                  <label className="block text-xs text-slate-500 dark:text-slate-400 mb-1.5 px-1">{t("admin.plans.planId")}</label>
                  <select value={userForm.subscriptionPlan} onChange={(e) => setUserForm({ ...userForm, subscriptionPlan: e.target.value })} className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 text-sm outline-none focus:border-teal-500 transition-all text-slate-900 dark:text-white appearance-none cursor-pointer">
                    {plans.map((p) => (
                      <option key={p.planId} value={p.planId}>{lang === "vi" ? p.nameVi : p.nameEn}</option>
                    ))}
                  </select>
                </div>
              </div>
              <div className="flex gap-3 pt-4">
                <button type="button" onClick={() => setUserModal({ open: false, user: null })} className={`${btnOutline} flex-1 py-3`}>{t("admin.plans.cancel")}</button>
                <button type="submit" disabled={saving} className={`${btnOutline} flex-1 py-3`}>{saving ? t("admin.plans.saving") : (userModal.user ? t("admin.plans.save") : t("admin.users.add"))}</button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}