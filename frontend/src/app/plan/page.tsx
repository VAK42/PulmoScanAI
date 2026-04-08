"use client";
import Link from "next/link";
import { CheckCircle2, Shield } from "lucide-react";
import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { getPublicPlans } from "@/services/adminService";
import { getPlanTheme } from "@/utils/planThemes";
import { useAuthStore } from "@/store/authStore";
import { useI18nStore } from "@/store/i18nStore";
import { Plan } from "@/types";
import apiClient from "@/services/apiClient";
export default function PlanPage() {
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
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors">
      <main className="max-w-7xl mx-auto px-6 py-16 animate-fade-in">
        <div className="text-center mb-16">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded bg-teal-100 dark:bg-teal-900/30 text-teal-700 dark:text-teal-300 text-sm mb-6 border border-teal-200 dark:border-teal-800">
            <Shield className="w-4 h-4" />
            <span>{t("pricing.heading")}</span>
          </div>
          <h1 className="text-4xl md:text-5xl text-slate-900 dark:text-white mb-4 tracking-tight">{t("pricing.heading")}</h1>
          <p className="text-slate-600 dark:text-slate-400 max-w-2xl mx-auto text-lg">{t("pricing.subheading")}</p>
          {isAuthenticated && user && (
            <div className="mt-6 inline-flex items-center gap-2 px-4 py-2 rounded bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
              <span className="text-sm text-slate-500 dark:text-slate-400 font-light">{t("plan.currentPlan")}</span>
              <span className="text-sm text-slate-900 dark:text-white font-medium">
                {userPlan?.nameEn ? (lang === "vi" ? userPlan.nameVi : userPlan.nameEn) : currentPlanId}
              </span>
            </div>
          )}
        </div>
        {plansLoading ? (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
            {[1, 2, 3, 4].map((i) => (
              <div key={i} className="p-8 rounded border border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 animate-pulse">
                <div className="h-6 bg-slate-200 dark:bg-slate-800 rounded mb-4 w-1/2" />
                <div className="h-10 bg-slate-200 dark:bg-slate-800 rounded mb-4 w-3/4" />
                <div className="h-4 bg-slate-200 dark:bg-slate-800 rounded mb-8 w-full" />
                <div className="h-10 bg-slate-200 dark:bg-slate-800 rounded w-full" />
              </div>
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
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
                  <div className={`w-14 h-14 rounded mb-6 flex items-center justify-center ${plan.isDefault ? "bg-slate-100 dark:bg-slate-800 text-slate-500 dark:text-slate-400" : theme.bg.replace("/10", "/30") || "bg-teal-100 dark:bg-teal-900/30"} ${theme.line}`}>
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
        <div className="mt-16 text-center">
          <p className="text-slate-500 dark:text-slate-400 text-sm">
            {t("plan.hipaa")}
          </p>
          {isAuthenticated && (
            <Link href="/dashboard" className="text-teal-600 dark:text-teal-400 text-sm mt-3 inline-block hover:underline cursor-pointer font-light">
              {t("plan.backDash")}
            </Link>
          )}
        </div>
      </main>
    </div>
  )
}