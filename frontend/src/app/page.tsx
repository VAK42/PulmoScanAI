"use client";
import Link from "next/link";
import { Activity, Shield, Zap, CheckCircle2, ChevronRight, Stethoscope, Layers, FileDigit, Server } from "lucide-react";
import { useState, useEffect } from "react";
import { useRouter } from "next/navigation";
import { getPublicPlans } from "@/services/adminService";
import { getPlanTheme } from "@/utils/planThemes";
import { useAuthStore } from "@/store/authStore";
import { useI18nStore } from "@/store/i18nStore";
import { Plan } from "@/types";
import apiClient from "@/services/apiClient";
export default function Home() {
  const [plans, setPlans] = useState<Plan[]>([]);
  const [plansLoading, setPlansLoading] = useState(true);
  const [loadingPlan, setLoadingPlan] = useState<string | null>(null);
  const router = useRouter();
  const { user, isAuthenticated, hydrate } = useAuthStore();
  const { t, lang } = useI18nStore();
  useEffect(() => {
    hydrate();
    getPublicPlans()
      .then(res => setPlans([...res].sort((a, b) => (a.sortOrder || 0) - (b.sortOrder || 0))))
      .catch(() => setPlans([]))
      .finally(() => setPlansLoading(false));
  }, [hydrate]);
  const defaultPlanId = plans.find(p => p.isDefault)?.planId || (plans.length > 0 ? plans[0].planId : "");
  const currentPlanId = user?.subscriptionPlan || defaultPlanId;
  const userPlan = plans.find(p => p.planId === currentPlanId);
  const formatPrice = (plan: Plan): string => {
    if (plan.priceVnd === -1) return t("pricing.contact");
    if (plan.priceVnd === 0) return t("pricing.free");
    return `${plan.priceVnd.toLocaleString("vi-VN")}₫`;
  };
  const handleUpgrade = async (plan: Plan) => {
    if (!isAuthenticated) {
      router.push("/register");
      return;
    }
    if (plan.isDefault) return;
    if (plan.priceVnd === -1) {
      window.location.href = `mailto:${process.env.NEXT_PUBLIC_CONTACT_EMAIL}`;
      return;
    }
    setLoadingPlan(plan.planId);
    try {
      const res = await apiClient.post("/payment/create", { plan: plan.planId });
      if (res.data.checkoutUrl) {
        window.location.href = res.data.checkoutUrl;
      } else {
        alert(t("plan.err.payFail"));
      }
    } catch (err: any) {
      alert(err.response?.data?.detail || t("plan.err.network"));
    } finally {
      setLoadingPlan(null);
    }
  };
  const getButtonState = (targetPlan: Plan) => {
    if (!isAuthenticated) return "register";
    if (targetPlan.planId === currentPlanId) return "current";
    if (userPlan && !userPlan.isDefault && !targetPlan.isDefault) return "blocked";
    if ((targetPlan.sortOrder || 0) > (userPlan?.sortOrder || 0)) return "upgrade";
    return "downgrade";
  };
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors text-slate-900 dark:text-slate-100">
      <section className="relative px-6 pt-44 pb-32 -mt-20 overflow-hidden flex flex-col items-center text-center">
        <img src="/0.jpeg" alt="0" className="absolute inset-0 w-full h-full object-cover object-center z-0 pointer-events-none" />
        <div className="absolute inset-0 bg-slate-900/70 z-0" />
        <div className="relative z-10 w-full flex flex-col items-center">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded bg-teal-100 dark:bg-teal-900/30 text-teal-700 dark:text-teal-300 text-sm mb-8 animate-fade-in border border-teal-200 dark:border-teal-800">
            <Activity className="w-4 h-4" />
            <span>{t("hero.badge")}</span>
          </div>
          <h1 className="text-5xl md:text-7xl text-white mb-6 tracking-tight max-w-4xl animate-slide-up" style={{ animationDelay: "100ms" }}>
            <span className="block">{t("hero.title1")}</span>
            <span className="block text-teal-400">{t("hero.title2")}</span>
          </h1>
          <p className="text-lg md:text-xl text-slate-300 mb-10 max-w-2xl animate-slide-up leading-relaxed drop-shadow-sm" style={{ animationDelay: "200ms" }}>
            {t("hero.desc")}
          </p>
          <div className="flex flex-col sm:flex-row items-center gap-4 animate-slide-up" style={{ animationDelay: "300ms" }}>
            <Link href="/register" className="w-full sm:w-auto px-8 py-4 rounded bg-teal-600 hover:bg-teal-700 text-white transition-all shadow-sm flex items-center justify-center gap-2 cursor-pointer">
              {t("hero.ctaPrimary")} <ChevronRight className="w-4 h-4" />
            </Link>
            <Link href="/features" className="w-full sm:w-auto px-8 py-4 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300 hover:border-teal-500 transition-all flex items-center justify-center cursor-pointer">
              {t("hero.ctaSecondary")}
            </Link>
          </div>
          <div className="mt-20 grid grid-cols-1 sm:grid-cols-3 gap-6 w-full max-w-4xl animate-fade-in" style={{ animationDelay: "400ms" }}>
            <div className="flex flex-col items-center justify-center p-6 border border-slate-200 dark:border-slate-800 rounded bg-white dark:bg-slate-900 shadow-sm transition-colors">
              <span className="text-4xl text-slate-900 dark:text-white tracking-tight">{t("stats.accuracy.val")}</span>
                <span className="text-sm text-slate-500 dark:text-slate-400 mt-2">{t("stats.accuracy.label")}</span>
            </div>
            <div className="flex flex-col items-center justify-center p-6 border border-slate-200 dark:border-slate-800 rounded bg-white dark:bg-slate-900 shadow-sm transition-colors">
              <span className="text-4xl text-slate-900 dark:text-white tracking-tight">{t("stats.time.val")}</span>
                <span className="text-sm text-slate-500 dark:text-slate-400 mt-2">{t("stats.time.label")}</span>
            </div>
            <div className="flex flex-col items-center justify-center p-6 border border-slate-200 dark:border-slate-800 rounded bg-white dark:bg-slate-900 shadow-sm transition-colors">
              <span className="text-4xl text-slate-900 dark:text-white tracking-tight">{t("stats.uptime.val")}</span>
                <span className="text-sm text-slate-500 dark:text-slate-400 mt-2">{t("stats.uptime.label")}</span>
            </div>
          </div>
        </div>
      </section>
      <section id="features" className="py-24 px-6 bg-white dark:bg-slate-900 transition-colors">
        <div className="max-w-7xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-4xl text-slate-900 dark:text-white mb-4 tracking-tight">{t("features.heading")}</h2>
            <p className="text-slate-600 dark:text-slate-400 max-w-2xl mx-auto text-lg">{t("features.subheading")}</p>
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6 md:gap-8">
            <FeatureCard icon={<FileDigit className="w-6 h-6" />} title={t("features.f1.title")} desc={t("features.f1.desc")} />
            <FeatureCard icon={<Layers className="w-6 h-6" />} title={t("features.f2.title")} desc={t("features.f2.desc")} />
            <FeatureCard icon={<Shield className="w-6 h-6" />} title={t("features.f3.title")} desc={t("features.f3.desc")} />
            <FeatureCard icon={<Stethoscope className="w-6 h-6" />} title={t("features.f4.title")} desc={t("features.f4.desc")} />
            <FeatureCard icon={<Server className="w-6 h-6" />} title={t("features.f5.title")} desc={t("features.f5.desc")} />
            <FeatureCard icon={<Zap className="w-6 h-6" />} title={t("features.f6.title")} desc={t("features.f6.desc")} />
          </div>
          <div className="mt-12 text-center">
            <Link href="/features" className="text-teal-600 dark:text-teal-400 hover:underline text-sm cursor-pointer">
              {t("hero.ctaSecondary")} →
            </Link>
          </div>
        </div>
      </section>
      <section id="how-it-works" className="py-24 px-6 text-center">
        <div className="max-w-5xl mx-auto">
          <h2 className="text-3xl md:text-4xl text-slate-900 dark:text-white mb-4 tracking-tight">{t("how.heading")}</h2>
          <p className="text-slate-600 dark:text-slate-400 mb-16 text-lg">{t("how.subheading")}</p>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-8 relative">
            <div className="hidden md:block absolute top-12 left-1/6 right-1/6 h-0.5 bg-slate-200 dark:bg-slate-800 -z-10" />
            <StepCard step="1" title={t("how.step1.title")} desc={t("how.step1.desc")} />
            <StepCard step="2" title={t("how.step2.title")} desc={t("how.step2.desc")} />
            <StepCard step="3" title={t("how.step3.title")} desc={t("how.step3.desc")} />
          </div>
        </div>
      </section>
      <section className="py-24 px-6 bg-white dark:bg-slate-900 transition-colors">
        <div className="max-w-7xl mx-auto text-center">
          <h2 className="text-3xl md:text-4xl text-slate-900 dark:text-white mb-4 tracking-tight">{t("pricing.heading")}</h2>
          <p className="text-slate-600 dark:text-slate-400 mb-16 text-lg max-w-2xl mx-auto">{t("pricing.subheading")}</p>
          {plansLoading ? (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 text-left">
              {[1, 2, 3, 4].map((i) => (
                <div key={i} className="p-8 rounded border border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950 animate-pulse">
                  <div className="h-6 bg-slate-200 dark:bg-slate-800 rounded mb-4 w-1/2" />
                  <div className="h-10 bg-slate-200 dark:bg-slate-800 rounded mb-4 w-3/4" />
                  <div className="h-4 bg-slate-200 dark:bg-slate-800 rounded mb-8 w-full" />
                  <div className="h-10 bg-slate-200 dark:bg-slate-800 rounded w-full" />
                </div>
              ))}
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6 text-left">
              {plans.map((plan) => {
                const btnState = getButtonState(plan);
                const isCurrent = btnState === "current";
                const isUpgrade = btnState === "upgrade";
                const isBlocked = btnState === "blocked";
                const isLoading = loadingPlan === plan.planId;
                const theme = getPlanTheme(plan.sortOrder || 0);
                return (
                  <div key={plan.planId} className={`relative p-8 rounded border-2 ${isCurrent ? "border-teal-500 shadow-xl shadow-teal-500/10 ring-1 ring-teal-500/20" : theme.color} ${theme.bg} bg-white dark:bg-slate-900 transition-all hover:shadow-lg flex flex-col`}>
                    {isCurrent && (
                      <div className="absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-1 bg-teal-600 text-white text-[10px] rounded shadow-sm z-20 flex items-center gap-1.5 border border-white/20">
                         <div className="w-1.5 h-1.5 rounded-full bg-white animate-pulse" />
                         {t("plan.active")}
                      </div>
                    )}
                    {theme.isPopular && !isCurrent && (
                      <div className="absolute -top-3 left-1/2 -translate-x-1/2 px-3 py-0.5 bg-slate-800 text-white text-[10px] rounded">{t("plan.popular")}</div>
                    )}
                    <div className={`w-14 h-14 rounded mb-6 flex items-center justify-center ${plan.isDefault ? "bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400" : theme.bg.replace("/10", "/30") || "bg-teal-100 dark:bg-teal-900/30"} ${theme.line.replace("text-", "text-")}`}>
                      {theme.icon}
                    </div>
                    <h3 className="text-xl text-slate-900 dark:text-white mb-1 tracking-tight">{lang === "vi" ? plan.nameVi : plan.nameEn}</h3>
                    <div className="text-3xl text-slate-900 dark:text-white tracking-tight mb-1">{formatPrice(plan)}</div>
                    {plan.priceVnd > 0 && (
                      <span className="text-xs text-slate-500 dark:text-slate-400 mb-4">{t("pricing.perMonth")}</span>
                    )}
                    <p className="text-slate-500 dark:text-slate-400 text-sm mb-6 flex-1">
                      {plan.priceVnd === -1 
                        ? t("pricing.enterprise.desc") 
                        : `${plan.dailyScanLimit >= 999999 ? t("admin.plans.unlimited") : `${plan.dailyScanLimit} ${t("plan.scansPerDay")}`}`}
                    </p>
                    <ul className="space-y-2.5 mb-8 w-full">
                      <li className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-300">
                        <CheckCircle2 className={`w-4 h-4 shrink-0 ${plan.isDefault ? "text-slate-400" : theme.line}`} />
                        <span>{plan.dailyScanLimit >= 999999 ? t("admin.plans.unlimited") : `${plan.dailyScanLimit} ${t("plan.scansPerDay")}`}</span>
                      </li>
                      {plan.features?.map((feat, i) => (
                        <li key={i} className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-300">
                          <CheckCircle2 className={`w-4 h-4 shrink-0 ${plan.isDefault ? "text-slate-400" : theme.line}`} />
                          <span>{t(`plan.f.${feat}`)}</span>
                        </li>
                      ))}
                    </ul>
                    {isCurrent ? (
                      <button disabled className="w-full py-3 rounded text-center bg-slate-100 dark:bg-slate-800 text-slate-400 dark:text-slate-500 border border-slate-200 dark:border-slate-700 cursor-not-allowed text-sm">
                        {t("plan.currentBtn")}
                      </button>
                    ) : isBlocked ? (
                      <button disabled className="w-full py-3 rounded text-center bg-slate-100 dark:bg-slate-800 text-slate-400 dark:text-slate-500 border border-slate-200 dark:border-slate-700 cursor-not-allowed text-sm">
                          {t("plan.activeOther")}
                      </button>
                    ) : btnState === "register" ? (
                      <Link href="/register" className={`w-full py-3 rounded text-center transition-colors flex items-center justify-center cursor-pointer text-sm ${theme.btn}`}>
                        {t("pricing.cta")}
                      </Link>
                    ) : isUpgrade || btnState === "downgrade" ? (
                      <button
                        onClick={() => handleUpgrade(plan)}
                        disabled={isLoading || plan.isDefault || (userPlan && !userPlan.isDefault)}
                        className={`w-full py-3 rounded text-center transition-colors cursor-pointer text-sm ${theme.btn} ${isLoading ? "opacity-70 cursor-not-allowed" : ""} ${(plan.isDefault || (userPlan && !userPlan.isDefault)) ? "opacity-50 cursor-not-allowed" : ""}`}
                      >
                        {isLoading ? t("plan.processing") : plan.priceVnd === -1 ? t("plan.contact") : isUpgrade ? t("plan.upgrade") : t("plan.switch")}
                      </button>
                    ) : null}
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </section>
      <section id="faq" className="py-24 px-6">
        <div className="max-w-3xl mx-auto">
          <div className="text-center mb-16">
            <h2 className="text-3xl md:text-4xl text-slate-900 dark:text-white mb-4 tracking-tight">{t("faq.heading")}</h2>
            <p className="text-slate-600 dark:text-slate-400 text-lg">{t("faq.subheading")}</p>
          </div>
          <div className="space-y-4">
            <FaqCard q={t("faq.q1")} a={t("faq.a1")} />
            <FaqCard q={t("faq.q2")} a={t("faq.a2")} />
            <FaqCard q={t("faq.q3")} a={t("faq.a3")} />
          </div>
        </div>
      </section>
      <footer className="border-t border-slate-200 dark:border-slate-800 text-center py-12 px-6">
        <p className="text-slate-500 dark:text-slate-400 text-sm">{t("footer.copyright")}</p>
      </footer>
    </div>
  )
}
function FeatureCard({ icon, title, desc }: { icon: React.ReactNode, title: string, desc: string }) {
  return (
    <div className="bg-slate-50 dark:bg-slate-950 p-8 rounded border border-slate-200 dark:border-slate-800 hover:border-teal-500 dark:hover:border-teal-500 transition-colors shadow-sm text-left group">
      <div className="w-12 h-12 rounded bg-teal-100 dark:bg-teal-900/30 text-teal-600 dark:text-teal-400 flex items-center justify-center mb-6 group-hover:scale-110 transition-transform">
        {icon}
      </div>
      <h3 className="text-xl text-slate-900 dark:text-white mb-3 tracking-tight">{title}</h3>
      <p className="text-slate-600 dark:text-slate-400 leading-relaxed text-sm">{desc}</p>
    </div>
  )
}
function StepCard({ step, title, desc }: { step: string, title: string, desc: string }) {
  return (
    <div className="flex flex-col items-center bg-white dark:bg-slate-900 p-8 rounded border border-slate-200 dark:border-slate-800 shadow-sm transition-colors">
      <div className="w-16 h-16 rounded bg-teal-100 dark:bg-teal-900/30 border border-teal-200 dark:border-teal-800 flex items-center justify-center text-teal-700 dark:text-teal-300 text-2xl mb-6">
        {step}
      </div>
      <h3 className="text-xl text-slate-900 dark:text-white mb-3 tracking-tight">{title}</h3>
      <p className="text-slate-600 dark:text-slate-400 text-sm leading-relaxed">{desc}</p>
    </div>
  )
}
function FaqCard({ q, a }: { q: string, a: string }) {
  return (
    <div className="bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 p-6 rounded text-left transition-colors">
      <h3 className="text-lg text-slate-900 dark:text-white mb-2 tracking-tight">{q}</h3>
      <p className="text-slate-600 dark:text-slate-400 text-sm leading-relaxed">{a}</p>
    </div>
  )
}