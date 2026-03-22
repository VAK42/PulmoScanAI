"use client";
import Link from "next/link";
import ThemeToggle from "./ThemeToggle";
import LangToggle from "./LangToggle";
import { useI18nStore } from "@/store/i18nStore";
import { useAuthStore } from "@/store/authStore";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { Activity } from "lucide-react";
export default function Navbar() {
  const { t } = useI18nStore();
  const { isAuthenticated, hydrate, logout } = useAuthStore();
  const router = useRouter();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    hydrate();
    setMounted(true);
  }, [hydrate]);
  const handleLogout = () => {
    logout();
    router.push("/login");
  };
  return (
    <nav className="fixed top-0 left-0 right-0 z-50 bg-slate-900/90 dark:bg-white/90 backdrop-blur-md border-b border-slate-800 dark:border-slate-200">
      <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-3 group">
          <div className="p-2 rounded border border-teal-800 dark:border-teal-200 bg-teal-900/30 dark:bg-teal-50 group-hover:bg-teal-900/50 dark:group-hover:bg-teal-100 transition-colors">
            <Activity className="w-6 h-6 text-teal-400 dark:text-teal-600" strokeWidth={2} />
          </div>
          <span className="text-xl text-white dark:text-slate-900 tracking-tight">PulmoScan AI</span>
        </Link>
        <div className="hidden md:flex items-center gap-6">
          <div className="flex items-center gap-2">
            <ThemeToggle />
            <LangToggle />
          </div>
          <div className="h-6 w-px bg-slate-700 dark:bg-slate-300" />
          {mounted && isAuthenticated ? (
            <>
              {useAuthStore.getState().user?.role === "admin" && (
                <Link href="/admin" className="text-slate-400 hover:text-white dark:text-slate-600 dark:hover:text-slate-900 transition-colors text-sm font-medium pr-2">
                  Admin
                </Link>
              )}
              <Link href="/dashboard" className="text-slate-400 hover:text-white dark:text-slate-600 dark:hover:text-slate-900 transition-colors text-sm ">
                {t("nav.dashboard")}
              </Link>
              <Link href="/upload" className="bg-teal-600 hover:bg-teal-700 text-white px-5 py-2.5 rounded text-sm shadow-sm transition-colors">
                {t("nav.newScan")}
              </Link>
              <button onClick={handleLogout} className="text-slate-400 hover:text-red-400 dark:text-slate-500 dark:hover:text-red-500 transition-colors text-sm ml-2">
                {t("nav.logout")}
              </button>
            </>
          ) : mounted ? (
            <>
              <Link href="/features" className="text-slate-400 hover:text-white dark:text-slate-600 dark:hover:text-slate-900 transition-colors text-sm ">
                {t("nav.features")}
              </Link>
              <Link href="/login" className="text-slate-400 hover:text-white dark:text-slate-600 dark:hover:text-slate-900 transition-colors text-sm ">
                {t("nav.login")}
              </Link>
              <Link href="/register" className="bg-teal-600 hover:bg-teal-700 text-white px-5 py-2.5 rounded text-sm shadow-sm transition-colors">
                {t("nav.register")}
              </Link>
            </>
          ) : null}
        </div>
      </div>
    </nav>
  )
}