"use client";
import Link from "next/link";
import { Activity, ArrowLeft } from "lucide-react";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { login, requestResetCode, resetPassword } from "@/services/authService";
import { getProfile } from "@/services/userService";
import { useAuthStore } from "@/store/authStore";
import { useI18nStore } from "@/store/i18nStore";
export default function LoginPage() {
  const [view, setView] = useState<"login" | "requestReset" | "otpReset">("login");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [resetEmail, setResetEmail] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [confirmNewPassword, setConfirmNewPassword] = useState("");
  const [otp, setOtp] = useState(["", "", "", "", "", ""]);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");
  const [loading, setLoading] = useState(false);
  const [resendCooldown, setResendCooldown] = useState(0);
  const otpRefs = useRef<(HTMLInputElement | null)[]>([]);
  const router = useRouter();
  const { setTokens, setUser } = useAuthStore();
  const { t } = useI18nStore();
  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      const tokens = await login({ email, password });
      setTokens(tokens.accessToken, tokens.refreshToken);
      const profile = await getProfile();
      setUser(profile);
      router.push("/dashboard");
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: string } } };
      setError(axiosErr.response?.data?.detail || t("auth.err.loginFail"));
    } finally {
      setLoading(false);
    }
  };
  const startCooldown = () => {
    setResendCooldown(60);
    const interval = setInterval(() => {
      setResendCooldown(prev => {
        if (prev <= 1) { clearInterval(interval); return 0; }
        return prev - 1;
      });
    }, 1000);
  };
  const handleRequestReset = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await requestResetCode(resetEmail);
      setView("otpReset");
      setOtp(["", "", "", "", "", ""]);
      startCooldown();
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: string } } };
      setError(axiosErr.response?.data?.detail || t("auth.err.sendCodeFail"));
    } finally {
      setLoading(false);
    }
  };
  const handleResend = async () => {
    if (resendCooldown > 0) return;
    setError("");
    setLoading(true);
    try {
      await requestResetCode(resetEmail);
      startCooldown();
    } catch {
      setError(t("auth.err.sendCodeFail"));
    } finally {
      setLoading(false);
    }
  };
  const handleOtpChange = (index: number, val: string) => {
    const sanitized = val.replace(/\D/g, "").slice(0, 1);
    const newOtp = [...otp];
    newOtp[index] = sanitized;
    setOtp(newOtp);
    if (sanitized && index < 5) otpRefs.current[index + 1]?.focus();
  };
  const handleOtpKeyDown = (index: number, e: React.KeyboardEvent) => {
    if (e.key === "Backspace" && !otp[index] && index > 0) otpRefs.current[index - 1]?.focus();
  };
  const handleResetPassword = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    const code = otp.join("");
    if (code.length < 6) { setError(t("auth.err.codeIncomplete")); return; }
    if (newPassword.length < 8) { setError(t("auth.err.passLength")); return; }
    if (newPassword !== confirmNewPassword) { setError(t("auth.err.passMatch")); return; }
    setLoading(true);
    try {
      await resetPassword({ email: resetEmail, code, newPassword });
      setSuccess(t("auth.reset.success"));
      setTimeout(() => { setView("login"); setSuccess(""); }, 2500);
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: string } } };
      setError(axiosErr.response?.data?.detail || t("auth.err.resetFail"));
    } finally {
      setLoading(false);
    }
  };
  const logoBlock = (
    <div className="text-center mb-8 flex flex-col items-center">
      <Link href="/" className="inline-flex items-center justify-center mb-6 cursor-pointer">
        <div className="w-12 h-12 rounded bg-teal-50 dark:bg-teal-900/40 border border-teal-200 dark:border-teal-800 flex items-center justify-center">
          <Activity className="w-6 h-6 text-teal-600 dark:text-teal-400" strokeWidth={2} />
        </div>
      </Link>
    </div>
  );
  return (
    <div className="min-h-screen flex items-center justify-center px-6 bg-slate-50 dark:bg-slate-950 transition-colors">
      <div className="w-full max-w-md bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-8 shadow-sm">
        {view === "login" && (
          <>
            {logoBlock}
            <div className="text-center mb-8">
              <h1 className="text-3xl text-slate-900 dark:text-white">{t("auth.login.title")}</h1>
              <p className="text-slate-500 dark:text-slate-400 mt-2">{t("auth.login.subtitle")}</p>
            </div>
            {error && <div className="mb-6 p-4 rounded bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800/50 text-red-600 dark:text-red-400 text-sm">{error}</div>}
            <form onSubmit={handleLogin} className="space-y-5">
              <div>
                <label htmlFor="loginEmail" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">{t("auth.email")}</label>
                <input id="loginEmail" type="email" value={email} onChange={e => setEmail(e.target.value)} required className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all" placeholder="you@example.com" />
              </div>
              <div>
                <div className="flex items-center justify-between mb-2">
                  <label htmlFor="loginPassword" className="text-sm text-slate-700 dark:text-slate-300">{t("auth.password")}</label>
                  <button type="button" onClick={() => { setView("requestReset"); setError(""); }} className="text-xs text-teal-600 dark:text-teal-400 hover:underline transition-colors cursor-pointer">{t("auth.forgot")}</button>
                </div>
                <input id="loginPassword" type="password" value={password} onChange={e => setPassword(e.target.value)} required className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all" placeholder="••••••••" />
              </div>
              <button type="submit" disabled={loading} className="w-full bg-teal-600 hover:bg-teal-700 dark:bg-teal-500 dark:hover:bg-teal-600 py-3 rounded text-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors shadow-sm cursor-pointer">
                {loading ? t("auth.login.loading") : t("auth.login.btn")}
              </button>
            </form>
            <p className="text-center text-slate-500 dark:text-slate-400 mt-6 text-sm">
              {t("auth.login.noAccount")}{" "}
              <Link href="/register" className="text-teal-600 dark:text-teal-400 hover:underline cursor-pointer">{t("auth.login.signup")}</Link>
            </p>
          </>
        )}
        {view === "requestReset" && (
          <>
            {logoBlock}
            <div className="text-center mb-8">
              <h1 className="text-3xl text-slate-900 dark:text-white">{t("auth.reset.title")}</h1>
              <p className="text-slate-500 dark:text-slate-400 mt-2">{t("auth.reset.subtitle")}</p>
            </div>
            {error && <div className="mb-6 p-4 rounded bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800/50 text-red-600 dark:text-red-400 text-sm">{error}</div>}
            <form onSubmit={handleRequestReset} className="space-y-5">
              <div>
                <label htmlFor="resetEmail" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">{t("auth.email")}</label>
                <input id="resetEmail" type="email" value={resetEmail} onChange={e => setResetEmail(e.target.value)} required className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all" placeholder="you@example.com" />
              </div>
              <button type="submit" disabled={loading} className="w-full bg-teal-600 hover:bg-teal-700 dark:bg-teal-500 dark:hover:bg-teal-600 py-3 rounded text-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors shadow-sm cursor-pointer">
                {loading ? t("auth.otp.sending") : t("auth.otp.sendCode")}
              </button>
            </form>
            <button type="button" onClick={() => { setView("login"); setError(""); }} className="mt-5 flex items-center gap-1 text-sm text-slate-500 hover:text-slate-700 dark:hover:text-slate-300 transition-colors cursor-pointer">
              <ArrowLeft className="w-4 h-4" /> {t("auth.otp.back")}
            </button>
          </>
        )}
        {view === "otpReset" && (
          <>
            {logoBlock}
            <div className="text-center mb-8">
              <h1 className="text-3xl text-slate-900 dark:text-white">{t("auth.otp.title")}</h1>
              <p className="text-slate-500 dark:text-slate-400 mt-2">{t("auth.otp.subtitle")} {resetEmail}</p>
            </div>
            {error && <div className="mb-6 p-4 rounded bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800/50 text-red-600 dark:text-red-400 text-sm">{error}</div>}
            {success && <div className="mb-6 p-4 rounded bg-green-50 dark:bg-green-900/20 border border-green-200 dark:border-green-800/50 text-green-600 dark:text-green-400 text-sm">{success}</div>}
            <form onSubmit={handleResetPassword} className="space-y-5">
              <div className="flex justify-center gap-3">
                {otp.map((digit, i) => (
                  <input
                    key={i}
                    ref={el => { otpRefs.current[i] = el; }}
                    type="text"
                    inputMode="numeric"
                    maxLength={1}
                    value={digit}
                    onChange={e => handleOtpChange(i, e.target.value)}
                    onKeyDown={e => handleOtpKeyDown(i, e)}
                    className="w-12 h-14 text-center text-2xl font-medium rounded bg-slate-50 dark:bg-slate-950 border-2 border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all"
                  />
                ))}
              </div>
              <div>
                <label htmlFor="newPassword" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">{t("auth.reset.newPassword")}</label>
                <input id="newPassword" type="password" value={newPassword} onChange={e => setNewPassword(e.target.value)} required className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all" placeholder="••••••••" />
              </div>
              <div>
                <label htmlFor="confirmNewPassword" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">{t("auth.confirm")}</label>
                <input id="confirmNewPassword" type="password" value={confirmNewPassword} onChange={e => setConfirmNewPassword(e.target.value)} required className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all" placeholder="••••••••" />
              </div>
              <button type="submit" disabled={loading} className="w-full bg-teal-600 hover:bg-teal-700 dark:bg-teal-500 dark:hover:bg-teal-600 py-3 rounded text-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors shadow-sm cursor-pointer">
                {loading ? t("auth.reset.loading") : t("auth.reset.btn")}
              </button>
              <div className="flex items-center justify-between text-sm">
                <button type="button" onClick={() => { setView("requestReset"); setError(""); }} className="flex items-center gap-1 text-slate-500 hover:text-slate-700 dark:hover:text-slate-300 transition-colors cursor-pointer">
                  <ArrowLeft className="w-4 h-4" /> {t("auth.otp.back")}
                </button>
                <button type="button" onClick={handleResend} disabled={resendCooldown > 0 || loading} className="text-teal-600 dark:text-teal-400 hover:underline disabled:opacity-50 disabled:cursor-not-allowed transition-colors cursor-pointer">
                  {resendCooldown > 0 ? `${t("auth.otp.resendIn")} ${resendCooldown}s` : t("auth.otp.resend")}
                </button>
              </div>
            </form>
          </>
        )}
      </div>
    </div>
  )
}