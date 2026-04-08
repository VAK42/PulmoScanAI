"use client";
import { useI18nStore } from "@/store/i18nStore";
export default function LangToggle() {
  const { lang, setLang } = useI18nStore();
  return (
    <div className="flex bg-slate-800 dark:bg-slate-100 p-1 rounded">
      <button
        onClick={() => setLang("en")}
        className={`px-2 py-1 text-xs cursor-pointer rounded transition-colors ${lang === "en" ? "bg-slate-600 dark:bg-white text-white dark:text-slate-900 shadow-sm" : "text-slate-400 hover:text-slate-200 dark:text-slate-500 dark:hover:text-slate-700"}`}
      >
        EN
      </button>
      <button
        onClick={() => setLang("vi")}
        className={`px-2 py-1 text-xs cursor-pointer rounded transition-colors ${lang === "vi" ? "bg-slate-600 dark:bg-white text-white dark:text-slate-900 shadow-sm" : "text-slate-400 hover:text-slate-200 dark:text-slate-500 dark:hover:text-slate-700"}`}
      >
        VI
      </button>
    </div>
  )
}