"use client";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { Activity } from "lucide-react";
import { useState } from "react";
import { getProfile } from "@/services/userService";
import { register } from "@/services/authService";
import { useAuthStore } from "@/store/authStore";
import { useI18nStore } from "@/store/i18nStore";
export default function RegisterPage() {
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const router = useRouter();
  const { setTokens, setUser } = useAuthStore();
  const { t } = useI18nStore();
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (password.length < 8) {
      setError(t("auth.err.passLength"));
      return;
    }
    if (password !== confirmPassword) {
      setError(t("auth.err.passMatch"));
      return;
    }
    setLoading(true);
    try {
      const tokens = await register({ email, password, fullName });
      setTokens(tokens.accessToken, tokens.refreshToken);
      const profile = await getProfile();
      setUser(profile);
      router.push("/dashboard");
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: string } } };
      setError(axiosErr.response?.data?.detail || t("auth.err.regFail"));
    } finally {
      setLoading(false);
    }
  };
  return (
    <div className="min-h-screen flex items-center justify-center px-6 bg-slate-50 dark:bg-slate-950 transition-colors">
      <div className="w-full max-w-md bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-8 shadow-sm">
        <div className="text-center mb-8 flex flex-col items-center">
          <Link href="/" className="inline-flex items-center justify-center mb-6">
            <div className="w-12 h-12 rounded bg-teal-50 dark:bg-teal-900/40 border border-teal-200 dark:border-teal-800 flex items-center justify-center">
              <Activity className="w-6 h-6 text-teal-600 dark:text-teal-400" strokeWidth={2} />
            </div>
          </Link>
          <h1 className="text-3xl text-slate-900 dark:text-white">{t("auth.register.title")}</h1>
          <p className="text-slate-500 dark:text-slate-400 mt-2">{t("auth.register.subtitle")}</p>
        </div>
        {error && (
          <div className="mb-6 p-4 rounded bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800/50 text-red-600 dark:text-red-400 text-sm ">
            {error}
          </div>
        )}
        <form onSubmit={handleSubmit} className="space-y-5">
          <div>
            <label htmlFor="fullName" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">
              {t("auth.fullName")}
            </label>
            <input
              id="fullName"
              type="text"
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              required
              className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all "
              placeholder={t("auth.fullName.ph")}
            />
          </div>
          <div>
            <label htmlFor="email" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">
              {t("auth.email")}
            </label>
            <input
              id="email"
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all "
              placeholder="you@example.com"
            />
          </div>
          <div>
            <label htmlFor="password" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">
              {t("auth.password")}
            </label>
            <input
              id="password"
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
              className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all "
              placeholder="••••••••"
            />
          </div>
          <div>
            <label htmlFor="confirmPassword" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">
              {t("auth.confirm")}
            </label>
            <input
              id="confirmPassword"
              type="password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
              required
              className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all "
              placeholder="••••••••"
            />
          </div>
          <button
            type="submit"
            disabled={loading}
            className="w-full bg-teal-600 hover:bg-teal-700 dark:bg-teal-500 dark:hover:bg-teal-600 py-3 rounded text-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors shadow-sm"
          >
            {loading ? t("auth.register.loading") : t("auth.register.btn")}
          </button>
        </form>
        <p className="text-center text-slate-500 dark:text-slate-400 mt-6 text-sm ">
          {t("auth.register.hasAccount")}{" "}
          <Link href="/login" className="text-teal-600 dark:text-teal-400 hover:underline">
            {t("auth.register.signin")}
          </Link>
        </p>
      </div>
    </div>
  )
}