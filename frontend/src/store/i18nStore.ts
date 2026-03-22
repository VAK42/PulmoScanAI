import { persist } from "zustand/middleware";
import { create } from "zustand";
import { en } from "@/i18n/en";
import { vi } from "@/i18n/vi";
type Language = "en" | "vi";
type Translations = typeof en;
interface I18nStore {
  lang: Language;
  setLang: (lang: Language) => void;
  t: (key: keyof Translations | string) => string;
}
const dictionaries: Record<Language, any> = { en, vi };
export const useI18nStore = create<I18nStore>()(
  persist(
    (set, get) => ({
      lang: "en",
      setLang: (lang: Language) => set({ lang }),
      t: (key: string) => {
        const lang = get().lang;
        return dictionaries[lang][key] || key;
      },
    }),
    { name: "i18nStorage" }
  )
);