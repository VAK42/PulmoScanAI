"use client";
import Link from "next/link";
import { Activity, ArrowLeft } from "lucide-react";
import { useRouter } from "next/navigation";
import { useRef, useState } from "react";
import { register, requestRegisterCode } from "@/services/authService";
import { getProfile } from "@/services/userService";
import { useAuthStore } from "@/store/authStore";
import { useI18nStore } from "@/store/i18nStore";
export default function RegisterPage() {
  const [step, setStep] = useState<"form" | "otp">("form");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [otp, setOtp] = useState(["", "", "", "", "", ""]);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);
  const [resendCooldown, setResendCooldown] = useState(0);
  const otpRefs = useRef<(HTMLInputElement | null)[]>([]);
  const router = useRouter();
  const { setTokens, setUser } = useAuthStore();
  const { t } = useI18nStore();
  const handleSendCode = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    if (password.length < 8) { setError(t("auth.err.passLength")); return; }
    if (password !== confirmPassword) { setError(t("auth.err.passMatch")); return; }
    setLoading(true);
    try {
      await requestRegisterCode(email);
      setStep("otp");
      startCooldown();
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: string } } };
      setError(axiosErr.response?.data?.detail || t("auth.err.sendCodeFail"));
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
  const handleResend = async () => {
    if (resendCooldown > 0) return;
    setError("");
    setLoading(true);
    try {
      await requestRegisterCode(email);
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
  const handleVerify = async (e: React.FormEvent) => {
    e.preventDefault();
    setError("");
    const code = otp.join("");
    if (code.length < 6) { setError(t("auth.err.codeIncomplete")); return; }
    setLoading(true);
    try {
      const tokens = await register({ email, password, fullName, code });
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
          <Link href="/" className="inline-flex items-center justify-center mb-6 cursor-pointer">
            <div className="w-12 h-12 rounded bg-teal-50 dark:bg-teal-900/40 border border-teal-200 dark:border-teal-800 flex items-center justify-center">
              <Activity className="w-6 h-6 text-teal-600 dark:text-teal-400" strokeWidth={2} />
            </div>
          </Link>
          <h1 className="text-3xl text-slate-900 dark:text-white">
            {step === "form" ? t("auth.register.title") : t("auth.otp.title")}
          </h1>
          <p className="text-slate-500 dark:text-slate-400 mt-2">
            {step === "form" ? t("auth.register.subtitle") : `${t("auth.otp.subtitle")} ${email}`}
          </p>
        </div>
        {error && (
          <div className="mb-6 p-4 rounded bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800/50 text-red-600 dark:text-red-400 text-sm">
            {error}
          </div>
        )}
        {step === "form" ? (
          <form onSubmit={handleSendCode} className="space-y-5">
            <div>
              <label htmlFor="regFullName" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">{t("auth.fullName")}</label>
              <input id="regFullName" type="text" value={fullName} onChange={e => setFullName(e.target.value)} required className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all" placeholder={t("auth.fullName.ph")} />
            </div>
            <div>
              <label htmlFor="regEmail" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">{t("auth.email")}</label>
              <input id="regEmail" type="email" value={email} onChange={e => setEmail(e.target.value)} required className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all" placeholder="you@example.com" />
            </div>
            <div>
              <label htmlFor="regPassword" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">{t("auth.password")}</label>
              <input id="regPassword" type="password" value={password} onChange={e => setPassword(e.target.value)} required className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all" placeholder="••••••••" />
            </div>
            <div>
              <label htmlFor="regConfirm" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">{t("auth.confirm")}</label>
              <input id="regConfirm" type="password" value={confirmPassword} onChange={e => setConfirmPassword(e.target.value)} required className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all" placeholder="••••••••" />
            </div>
            <button type="submit" disabled={loading} className="w-full bg-teal-600 hover:bg-teal-700 dark:bg-teal-500 dark:hover:bg-teal-600 py-3 rounded text-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors shadow-sm cursor-pointer">
              {loading ? t("auth.otp.sending") : t("auth.otp.sendCode")}
            </button>
          </form>
        ) : (
          <form onSubmit={handleVerify} className="space-y-6">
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
            <button type="submit" disabled={loading} className="w-full bg-teal-600 hover:bg-teal-700 dark:bg-teal-500 dark:hover:bg-teal-600 py-3 rounded text-white disabled:opacity-50 disabled:cursor-not-allowed transition-colors shadow-sm cursor-pointer">
              {loading ? t("auth.register.loading") : t("auth.register.btn")}
            </button>
            <div className="flex items-center justify-between text-sm">
              <button type="button" onClick={() => setStep("form")} className="flex items-center gap-1 text-slate-500 hover:text-slate-700 dark:hover:text-slate-300 transition-colors cursor-pointer">
                <ArrowLeft className="w-4 h-4" /> {t("auth.otp.back")}
              </button>
              <button type="button" onClick={handleResend} disabled={resendCooldown > 0 || loading} className="text-teal-600 dark:text-teal-400 hover:underline disabled:opacity-50 disabled:cursor-not-allowed transition-colors cursor-pointer">
                {resendCooldown > 0 ? `${t("auth.otp.resendIn")} ${resendCooldown}s` : t("auth.otp.resend")}
              </button>
            </div>
          </form>
        )}
        <p className="text-center text-slate-500 dark:text-slate-400 mt-6 text-sm">
          {t("auth.register.hasAccount")}{" "}
          <Link href="/login" className="text-teal-600 dark:text-teal-400 hover:underline cursor-pointer">{t("auth.register.signin")}</Link>
        </p>
      </div>
    </div>
  )
}