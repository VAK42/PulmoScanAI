"use client";
import Link from "next/link";
import { Activity, Shield, Zap, CheckCircle2, ChevronRight, Stethoscope, Layers, FileDigit, Server } from "lucide-react";
import { useState } from "react";
import { useI18nStore } from "@/store/i18nStore";
import { baseUrl } from "@/services/apiClient";
import heroBg from "@/assets/0.jpeg";
export default function Home() {
  const { t } = useI18nStore();
  const [loadingPlan, setLoadingPlan] = useState<string | null>(null);
  const handleCheckout = async (plan: string) => {
    if (plan === "basic" || plan === "enterprise") {
      window.location.href = "/register";
      return;
    }
    const token = typeof window !== "undefined" ? localStorage.getItem("token") : null;
    if (!token) {
      window.location.href = "/register";
      return;
    }
    setLoadingPlan(plan);
    try {
      const res = await fetch(`${baseUrl}/payment/create`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`
        },
        body: JSON.stringify({ plan })
      });
      const data = await res.json();
      if (res.ok && data.checkoutUrl) {
        window.location.href = data.checkoutUrl;
      } else {
        alert(data.detail || "Payment Initialization Failed!");
      }
    } catch (e) {
      console.error(e);
      alert("Network Error!");
    } finally {
      setLoadingPlan(null);
    }
  }
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors">
      <section className="relative px-6 pt-44 pb-32 -mt-20 overflow-hidden flex flex-col items-center text-center">
        <div 
          className="absolute inset-0 z-0" 
          style={{ 
            backgroundImage: `url(${heroBg})`, 
            backgroundSize: 'cover', 
            backgroundPosition: 'center',
            backgroundAttachment: 'fixed'
          }} 
        />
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
            <Link href="/register" className="w-full sm:w-auto px-8 py-4 rounded bg-teal-600 hover:bg-teal-700 text-white transition-all shadow-sm flex items-center justify-center gap-2">
              {t("hero.ctaPrimary")} <ChevronRight className="w-4 h-4" />
            </Link>
            <Link href="/features" className="w-full sm:w-auto px-8 py-4 rounded bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300 hover:border-teal-500 transition-all flex items-center justify-center">
              {t("hero.ctaSecondary")}
            </Link>
          </div>
          <div className="mt-20 grid grid-cols-1 sm:grid-cols-3 gap-6 w-full max-w-4xl animate-fade-in" style={{ animationDelay: "400ms" }}>
            <div className="flex flex-col items-center justify-center p-6 border border-slate-200 dark:border-slate-800 rounded bg-white dark:bg-slate-900 shadow-sm transition-colors">
              <span className="text-4xl text-slate-900 dark:text-white tracking-tight">{t("stats.accuracy.val")}</span>
              <span className="text-sm text-slate-500 dark:text-slate-400 mt-2 uppercase tracking-wider">{t("stats.accuracy.label")}</span>
            </div>
            <div className="flex flex-col items-center justify-center p-6 border border-slate-200 dark:border-slate-800 rounded bg-white dark:bg-slate-900 shadow-sm transition-colors">
              <span className="text-4xl text-slate-900 dark:text-white tracking-tight">{t("stats.time.val")}</span>
              <span className="text-sm text-slate-500 dark:text-slate-400 mt-2 uppercase tracking-wider">{t("stats.time.label")}</span>
            </div>
            <div className="flex flex-col items-center justify-center p-6 border border-slate-200 dark:border-slate-800 rounded bg-white dark:bg-slate-900 shadow-sm transition-colors">
              <span className="text-4xl text-slate-900 dark:text-white tracking-tight">{t("stats.uptime.val")}</span>
              <span className="text-sm text-slate-500 dark:text-slate-400 mt-2 uppercase tracking-wider">{t("stats.uptime.label")}</span>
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
            <FeatureCard 
              icon={<FileDigit className="w-6 h-6" />}
              title={t("features.f1.title")}
              desc={t("features.f1.desc")}
            />
            <FeatureCard 
              icon={<Layers className="w-6 h-6" />}
              title={t("features.f2.title")}
              desc={t("features.f2.desc")}
            />
            <FeatureCard 
              icon={<Shield className="w-6 h-6" />}
              title={t("features.f3.title")}
              desc={t("features.f3.desc")}
            />
            <FeatureCard 
              icon={<Stethoscope className="w-6 h-6" />}
              title={t("features.f4.title")}
              desc={t("features.f4.desc")}
            />
            <FeatureCard 
              icon={<Server className="w-6 h-6" />}
              title={t("features.f5.title")}
              desc={t("features.f5.desc")}
            />
            <FeatureCard 
              icon={<Zap className="w-6 h-6" />}
              title={t("features.f6.title")}
              desc={t("features.f6.desc")}
            />
          </div>
          <div className="mt-12 text-center">
            <Link href="/features" className="text-teal-600 dark:text-teal-400 hover:underline uppercase tracking-wider text-sm">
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
          <div className="grid grid-cols-1 md:grid-cols-2 flex flex-wrap lg:grid-cols-4 gap-6 text-left">
            <PricingCard title={t("pricing.basic.title")} price={t("pricing.basic.price")} desc={t("pricing.basic.desc")} list1={t("pricing.list1")} list2={t("pricing.list2")} list3={t("pricing.list3")} cta={t("pricing.cta")} planId="basic" onCheckout={handleCheckout} />
            <PricingCard title={t("pricing.pro.title")} price={t("pricing.pro.price")} desc={t("pricing.pro.desc")} list1={t("pricing.list1")} list2={t("pricing.list2")} list3={t("pricing.list3")} cta={t("pricing.cta")} highlighted planId="pro" onCheckout={handleCheckout} isLoading={loadingPlan === "pro"} />
            <PricingCard title={t("pricing.ultra.title")} price={t("pricing.ultra.price")} desc={t("pricing.ultra.desc")} list1={t("pricing.list1")} list2={t("pricing.list2")} list3={t("pricing.list3")} cta={t("pricing.cta")} planId="ultra" onCheckout={handleCheckout} isLoading={loadingPlan === "ultra"} />
            <PricingCard title={t("pricing.enterprise.title")} price={t("pricing.enterprise.price")} desc={t("pricing.enterprise.desc")} list1={t("pricing.list1")} list2={t("pricing.list2")} list3={t("pricing.list3")} cta={t("pricing.cta")} planId="enterprise" onCheckout={handleCheckout} />
          </div>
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
function PricingCard({ title, price, desc, list1, list2, list3, cta, highlighted = false, planId, onCheckout, isLoading }: { title: string, price: string, desc: string, list1: string, list2: string, list3: string, cta: string, highlighted?: boolean, planId?: string, onCheckout?: (plan: string) => void, isLoading?: boolean }) {
  return (
    <div className={`p-8 rounded border ${highlighted ? "border-teal-500 bg-teal-50/50 dark:bg-teal-900/10 shadow-md" : "border-slate-200 dark:border-slate-800 bg-slate-50 dark:bg-slate-950"} transition-colors flex flex-col items-center sm:items-start`}>
      <h3 className="text-xl text-slate-900 dark:text-white mb-2">{title}</h3>
      <div className="text-4xl text-slate-900 dark:text-white tracking-tight mb-2">{price}</div>
      <p className="text-slate-600 dark:text-slate-400 text-sm mb-6 flex-1">{desc}</p>
      <ul className="space-y-3 mb-8 w-full">
        <li className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-300">
          <CheckCircle2 className="w-5 h-5 text-teal-600 dark:text-teal-400" />
          <span>{list1}</span>
        </li>
        <li className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-300">
          <CheckCircle2 className="w-5 h-5 text-teal-600 dark:text-teal-400" />
          <span>{list2}</span>
        </li>
        <li className="flex items-center gap-2 text-sm text-slate-700 dark:text-slate-300">
          <CheckCircle2 className="w-5 h-5 text-teal-600 dark:text-teal-400" />
          <span>{list3}</span>
        </li>
      </ul>
      {planId && onCheckout ? (
        <button 
          onClick={() => onCheckout(planId)}
          disabled={isLoading}
          className={`w-full py-3 rounded text-center transition-colors ${highlighted ? "bg-teal-600 hover:bg-teal-700 text-white" : "bg-slate-200 dark:bg-slate-800 text-slate-900 dark:text-white hover:bg-slate-300 dark:hover:bg-slate-700"} ${isLoading ? "opacity-70 cursor-not-allowed" : ""}`}>
          {isLoading ? "Processing..." : cta}
        </button>
      ) : (
        <Link href="/register" className={`w-full py-3 rounded text-center transition-colors flex items-center justify-center ${highlighted ? "bg-teal-600 hover:bg-teal-700 text-white" : "bg-slate-200 dark:bg-slate-800 text-slate-900 dark:text-white hover:bg-slate-300 dark:hover:bg-slate-700"}`}>
          {cta}
        </Link>
      )}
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