"use client";
import Link from "next/link";
import ThemeToggle from "./ThemeToggle";
import LangToggle from "./LangToggle";
import { useI18nStore } from "@/store/i18nStore";
import { useAuthStore } from "@/store/authStore";
import { Activity, LogOut } from "lucide-react";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
export default function Navbar() {
  const { t } = useI18nStore();
  const { isAuthenticated, user, logout } = useAuthStore();
  const router = useRouter();
  const [mounted, setMounted] = useState(false);
  useEffect(() => {
    setMounted(true);
  }, []);
  const handleLogout = () => {
    logout();
    router.push("/login");
  };
  return (
    <nav className="fixed top-0 left-0 right-0 z-50 bg-slate-900/90 backdrop-blur-md border-b border-slate-800">
      <div className="max-w-7xl mx-auto px-6 py-4 flex items-center justify-between">
        <Link href="/" className="flex items-center gap-3 group cursor-pointer">
          <div className="p-2 rounded border border-teal-800 bg-teal-900/30 group-hover:bg-teal-900/50 transition-colors">
            <Activity className="w-6 h-6 text-teal-400" strokeWidth={2} />
          </div>
          <span className="text-xl text-white tracking-tight">PulmoScan AI</span>
        </Link>
        <div className="hidden md:flex items-center gap-6">
          <div className="flex items-center gap-2">
            <ThemeToggle />
            <LangToggle />
          </div>
          <div className="h-6 w-px bg-slate-700" />
          {mounted && isAuthenticated ? (
            <>
              {user?.role !== "admin" && (
                <>
                  <Link href="/dashboard" className="text-slate-400 hover:text-white transition-colors text-sm cursor-pointer">
                    {t("nav.dashboard")}
                  </Link>
                  <Link href="/patients" className="text-slate-400 hover:text-white transition-colors text-sm cursor-pointer">
                    {t("nav.patients")}
                  </Link>
                  <Link href="/plan" className="text-slate-400 hover:text-white transition-colors text-sm cursor-pointer">
                    {t("pricing.heading")}
                  </Link>
                  <Link href="/upload" className="bg-teal-600 hover:bg-teal-700 text-white px-5 py-2.5 rounded text-sm shadow-sm transition-colors cursor-pointer">
                    {t("nav.newScan")}
                  </Link>
                </>
              )}
              <button
                onClick={handleLogout}
                className="flex items-center gap-2 px-4 py-2 text-sm font-medium text-slate-300 hover:text-white border border-slate-700 hover:border-red-500/50 hover:bg-red-500/10 rounded transition-all cursor-pointer"
              >
                <LogOut className="w-4 h-4" />
                {t("nav.logout")}
              </button>
            </>
          ) : mounted ? (
            <>
              <Link href="/features" className="text-slate-400 hover:text-white transition-colors text-sm cursor-pointer">
                {t("nav.features")}
              </Link>
              <Link href="/plan" className="text-slate-400 hover:text-white transition-colors text-sm cursor-pointer">
                {t("pricing.heading")}
              </Link>
              <Link href="/login" className="text-slate-400 hover:text-white transition-colors text-sm cursor-pointer">
                {t("nav.login")}
              </Link>
              <Link href="/register" className="bg-teal-600 hover:bg-teal-700 text-white px-5 py-2.5 rounded text-sm shadow-sm transition-colors cursor-pointer">
                {t("nav.register")}
              </Link>
            </>
          ) : null}
        </div>
      </div>
    </nav>
  )
}