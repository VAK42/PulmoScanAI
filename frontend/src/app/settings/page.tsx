"use client";
import Link from "next/link";
import { User as UserIcon, Mail, Lock, Shield, Trash2, Save, ArrowLeft, AlertTriangle, CheckCircle, X, Loader2 } from "lucide-react";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getProfile, updateProfile, changePassword, deleteProfile } from "@/services/userService";
import { useAuthStore } from "@/store/authStore";
import { useI18nStore } from "@/store/i18nStore";
import { User } from "@/types";
export default function SettingsPage() {
  const [user, setUserData] = useState<User | null>(null);
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [fullName, setFullName] = useState("");
  const [oldPassword, setOldPassword] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmPass, setConfirmPass] = useState("");
  const [msg, setMsg] = useState<{ type: "success" | "error"; text: string } | null>(null);
  const [deleteModal, setDeleteModal] = useState(false);
  const [confirmEmail, setConfirmEmail] = useState("");
  const [isDeleting, setIsDeleting] = useState(false);
  const router = useRouter();
  const { setUser, logout } = useAuthStore();
  const { t } = useI18nStore();
  useEffect(() => {
    const fetchData = async () => {
      try {
        const profile = await getProfile();
        setUserData(profile);
        setFullName(profile.fullName);
      } catch {
        logout();
        router.push("/login");
      } finally {
        setLoading(false);
      }
    };
    fetchData();
  }, [logout, router]);
  const handleUpdateProfile = async (e: React.FormEvent) => {
    e.preventDefault();
    setSaving(true);
    setMsg(null);
    try {
      const updated = await updateProfile({ fullName });
      setUserData(updated);
      setUser(updated);
      setMsg({ type: "success", text: t("settings.success") });
    } catch {
      setMsg({ type: "error", text: t("auth.err.regFail") });
    } finally {
      setSaving(false);
    }
  };
  const handleChangePassword = async (e: React.FormEvent) => {
    e.preventDefault();
    if (newPassword !== confirmPass) {
      setMsg({ type: "error", text: t("auth.err.passMatch") });
      return;
    }
    setSaving(true);
    setMsg(null);
    try {
      await changePassword({ oldPassword, newPassword });
      setMsg({ type: "success", text: t("settings.success") });
      setOldPassword("");
      setNewPassword("");
      setConfirmPass("");
    } catch (err: any) {
      setMsg({ type: "error", text: err.response?.data?.detail || t("auth.err.loginFail") });
    } finally {
      setSaving(false);
    }
  };
  const handleDeleteAccount = async () => {
    if (confirmEmail !== user?.email) return;
    setIsDeleting(true);
    try {
      await deleteProfile();
      logout();
      router.push("/");
    } catch {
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
  const inputBase = "w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 px-10 py-2.5 rounded text-sm outline-none focus:border-teal-500 transition-all font-light";
  const btnBase = "flex items-center justify-center border transition-all cursor-pointer rounded text-sm disabled:opacity-50";
  const btnOutline = `${btnBase} border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:border-teal-500/50 hover:bg-teal-500/10`;
  const btnDanger = `${btnBase} border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:border-red-500/50 hover:bg-red-500/10`;
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors pb-12">
      <div className="max-w-4xl mx-auto px-6 py-8 animate-fade-in">
        <Link href="/dashboard" className="inline-flex items-center gap-2 text-slate-500 hover:text-teal-600 transition-colors mb-8 group">
          <ArrowLeft className="w-4 h-4 group-hover:-translate-x-1 transition-transform" />
          <span className="text-sm font-light">{t("plan.backDash")}</span>
        </Link>
        <div className="mb-12">
          <h1 className="text-4xl text-slate-900 dark:text-white font-light tracking-tight italic uppercase">{t("settings.title")}</h1>
          <p className="text-slate-500 dark:text-slate-400 mt-2 font-light">{t("settings.subtitle")}</p>
        </div>
        {msg && (
          <div className={`mb-8 p-4 rounded border flex items-center gap-3 animate-slide-up ${msg.type === "success" ? "bg-emerald-50 border-emerald-100 text-emerald-700 dark:bg-emerald-500/10 dark:text-emerald-400 dark:border-emerald-500/20" : "bg-red-50 border-red-100 text-red-700 dark:bg-red-500/10 dark:text-red-400 dark:border-red-500/20"}`}>
            {msg.type === "success" ? <CheckCircle className="w-5 h-5" /> : <AlertTriangle className="w-5 h-5" />}
            <span className="text-sm">{msg.text}</span>
          </div>
        )}
        <div className="space-y-8">
          <section className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded overflow-hidden shadow-sm hover:border-teal-500/30 transition-colors">
            <div className="p-6 border-b border-slate-100 dark:border-slate-800 bg-slate-50/30 dark:bg-slate-900/50">
              <h2 className="text-lg text-slate-900 dark:text-white font-medium flex items-center gap-2"><UserIcon className="w-5 h-5 text-teal-500" />{t("settings.profile")}</h2>
              <p className="text-slate-500 dark:text-slate-400 text-xs mt-1">{t("settings.profile.desc")}</p>
            </div>
            <form onSubmit={handleUpdateProfile} className="p-8 space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
                <div className="space-y-2">
                  <label className="text-xs font-medium text-slate-500 uppercase tracking-wider">{t("auth.email")}</label>
                  <div className="relative">
                    <Mail className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                    <input type="email" value={user?.email} readOnly className={`${inputBase} opacity-60 cursor-not-allowed`} />
                  </div>
                  <p className="text-[10px] text-slate-400 italic">{t("settings.email.readonly")}</p>
                </div>
                <div className="space-y-2">
                  <label className="text-xs font-medium text-slate-500 uppercase tracking-wider">{t("auth.fullName")}</label>
                  <div className="relative">
                    <UserIcon className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                    <input type="text" value={fullName} onChange={(e) => setFullName(e.target.value)} required className={inputBase} />
                  </div>
                </div>
              </div>
              <div className="flex justify-end pt-4">
                <button type="submit" disabled={saving} className={`${btnOutline} px-6 py-2.5 gap-2`}>{saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}{t("settings.save")}</button>
              </div>
            </form>
          </section>
          <section className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded overflow-hidden shadow-sm hover:border-teal-500/30 transition-colors">
            <div className="p-6 border-b border-slate-100 dark:border-slate-800 bg-slate-50/30 dark:bg-slate-900/50">
              <h2 className="text-lg text-slate-900 dark:text-white font-medium flex items-center gap-2"><Lock className="w-5 h-5 text-teal-500" />{t("settings.password")}</h2>
              <p className="text-slate-500 dark:text-slate-400 text-xs mt-1">{t("settings.password.desc")}</p>
            </div>
            <form onSubmit={handleChangePassword} className="p-8 space-y-6">
              <div className="grid grid-cols-1 md:grid-cols-3 gap-6">
                <div className="space-y-2">
                  <label className="text-xs font-medium text-slate-500 uppercase tracking-wider">{t("auth.password")}</label>
                  <div className="relative">
                    <Shield className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                    <input type="password" value={oldPassword} onChange={(e) => setOldPassword(e.target.value)} required className={inputBase} />
                  </div>
                </div>
                <div className="space-y-2">
                  <label className="text-xs font-medium text-slate-500 uppercase tracking-wider">{t("auth.reset.newPassword")}</label>
                  <div className="relative">
                    <Lock className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                    <input type="password" value={newPassword} onChange={(e) => setNewPassword(e.target.value)} required className={inputBase} />
                  </div>
                </div>
                <div className="space-y-2">
                  <label className="text-xs font-medium text-slate-500 uppercase tracking-wider">{t("auth.confirm")}</label>
                  <div className="relative">
                    <CheckCircle className="absolute left-3 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
                    <input type="password" value={confirmPass} onChange={(e) => setConfirmPass(e.target.value)} required className={inputBase} />
                  </div>
                </div>
              </div>
              <div className="flex justify-end pt-4">
                <button type="submit" disabled={saving} className={`${btnOutline} px-6 py-2.5 gap-2`}>{saving ? <Loader2 className="w-4 h-4 animate-spin" /> : <Save className="w-4 h-4" />}{t("auth.reset.btn")}</button>
              </div>
            </form>
          </section>
          <section className="bg-white dark:bg-slate-900 border border-red-200 dark:border-red-900/30 rounded overflow-hidden shadow-sm transition-colors">
            <div className="p-6 border-b border-red-100 dark:border-red-900/20 bg-red-50/30 dark:bg-red-900/10">
              <h2 className="text-lg text-red-600 dark:text-red-400 font-medium flex items-center gap-2"><AlertTriangle className="w-5 h-5" />{t("settings.danger")}</h2>
              <p className="text-red-500/70 dark:text-red-400/50 text-xs mt-1">{t("settings.danger.desc")}</p>
            </div>
            <div className="p-8 flex flex-col md:flex-row items-center justify-between gap-6">
              <div className="font-light text-sm text-slate-500 dark:text-slate-400"><p>{t("settings.delete.desc")}</p></div>
              <button onClick={() => setDeleteModal(true)} className={`${btnDanger} px-6 py-2.5 gap-2`}>
                <Trash2 className="w-4 h-4" />
                {t("settings.delete.title")}
              </button>
            </div>
          </section>
        </div>
      </div>
      {deleteModal && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in">
          <div className="bg-white dark:bg-slate-900 w-full max-w-md rounded shadow-2xl overflow-hidden border border-slate-200 dark:border-slate-800 animate-scale-in">
            <div className="p-6 border-b border-slate-100 dark:border-slate-800 flex justify-between items-center bg-slate-50/50 dark:bg-slate-900/50">
              <h3 className="text-xl text-slate-900 dark:text-white font-light flex items-center gap-2"><Trash2 className="w-5 h-5 text-red-500" />{t("settings.delete.title")}</h3>
              <button onClick={() => setDeleteModal(false)} className="p-2 hover:bg-slate-200 dark:hover:bg-slate-800 rounded transition-colors text-slate-500 duration-200 cursor-pointer"><X className="w-5 h-5" /></button>
            </div>
            <div className="p-8 space-y-6">
              <div className="bg-red-50 dark:bg-red-950/20 border border-red-100 dark:border-red-900/30 p-4 rounded flex items-start gap-3"><AlertTriangle className="w-5 h-5 text-red-500 shrink-0 mt-0.5" /><p className="text-xs text-red-700 dark:text-red-400 leading-relaxed font-medium capitalize">{t("settings.delete.desc")}</p></div>
              <div className="space-y-3">
                <p className="text-sm text-slate-600 dark:text-slate-400 font-light">{t("settings.delete.confirm")}</p>
                <div className="bg-slate-100 dark:bg-slate-800 border-2 border-slate-200 dark:border-slate-700 p-3 rounded text-center select-all font-mono text-xs text-slate-900 dark:text-white">{user?.email}</div>
                <input type="text" value={confirmEmail} onChange={(e) => setConfirmEmail(e.target.value)} placeholder={t("settings.delete.verify")} className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-300 dark:border-slate-700 px-4 py-3 rounded text-sm outline-none focus:border-red-500 transition-all font-medium text-center" />
              </div>
              <div className="pt-4">
                <button onClick={handleDeleteAccount} disabled={confirmEmail !== user?.email || isDeleting} className={`${btnDanger} w-full py-3.5 font-normal shadow-lg gap-3 cursor-pointer`}>
                  {isDeleting ? <Loader2 className="w-5 h-5 animate-spin" /> : <Trash2 className="w-5 h-5" />}
                  {isDeleting ? t("admin.plans.saving") : t("settings.delete.btn")}
                </button>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}