"use client";
import Link from "next/link";
import { Shield, Zap, Stethoscope, Layers, FileDigit, Server, ChevronRight } from "lucide-react";
import { useI18nStore } from "@/store/i18nStore";
export default function FeaturesPage() {
  const { t } = useI18nStore();
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors py-24 px-6 text-center md:text-left">
      <div className="max-w-7xl mx-auto">
        <div className="mb-16 text-center">
          <h1 className="text-4xl md:text-5xl text-slate-900 dark:text-white mb-6 tracking-tight">{t("features.heading")}</h1>
          <p className="text-slate-600 dark:text-slate-400 max-w-2xl mx-auto text-lg leading-relaxed">
            {t("features.subheading")} {t("features.description")}
          </p>
        </div>
        <div className="space-y-16">
          <FeatureDetail 
            title={t("features.f1.title")}
            desc={t("features.f1.desc")}
            icon={<FileDigit className="w-10 h-10 text-teal-600 dark:text-teal-400" />}
            moreInfo={t("features.f1.more")}
          />
          <FeatureDetail 
            title={t("features.f2.title")}
            desc={t("features.f2.desc")}
            icon={<Layers className="w-10 h-10 text-teal-600 dark:text-teal-400" />}
            moreInfo={t("features.f2.more")}
          />
          <FeatureDetail 
            title={t("features.f3.title")}
            desc={t("features.f3.desc")}
            icon={<Shield className="w-10 h-10 text-teal-600 dark:text-teal-400" />}
            moreInfo={t("features.f3.more")}
          />
          <FeatureDetail 
            title={t("features.f4.title")}
            desc={t("features.f4.desc")}
            icon={<Stethoscope className="w-10 h-10 text-teal-600 dark:text-teal-400" />}
            moreInfo={t("features.f4.more")}
          />
          <FeatureDetail 
            title={t("features.f5.title")}
            desc={t("features.f5.desc")}
            icon={<Server className="w-10 h-10 text-teal-600 dark:text-teal-400" />}
            moreInfo={t("features.f5.more")}
          />
          <FeatureDetail 
            title={t("features.f6.title")}
            desc={t("features.f6.desc")}
            icon={<Zap className="w-10 h-10 text-teal-600 dark:text-teal-400" />}
            moreInfo={t("features.f6.more")}
          />
        </div>
        <div className="mt-24 text-center">
          <Link href="/register" className="inline-flex items-center gap-2 px-8 py-4 rounded bg-teal-600 hover:bg-teal-700 text-white transition-all shadow-sm cursor-pointer">
            {t("hero.ctaPrimary")} <ChevronRight className="w-4 h-4" />
          </Link>
        </div>
      </div>
    </div>
  )
}
function FeatureDetail({ title, desc, icon, moreInfo }: { title: string, desc: string, icon: React.ReactNode, moreInfo: string }) {
  return (
    <div className="flex flex-col md:flex-row gap-8 items-start bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 p-8 rounded shadow-sm transition-colors text-left">
      <div className="w-20 h-20 shrink-0 bg-teal-50 dark:bg-teal-900/30 rounded flex items-center justify-center border border-teal-100 dark:border-teal-800">
        {icon}
      </div>
      <div>
        <h2 className="text-2xl text-slate-900 dark:text-white mb-2 tracking-tight">{title}</h2>
        <p className="text-slate-700 dark:text-slate-300 text-lg mb-4">{desc}</p>
        <p className="text-slate-500 dark:text-slate-400 text-sm leading-relaxed">{moreInfo}</p>
      </div>
    </div>
  )
}