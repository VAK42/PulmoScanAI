"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { uploadScan } from "@/services/scanService";
import { useI18nStore } from "@/store/i18nStore";
import UploadZone from "@/components/uploadZone/UploadZone";
export default function UploadPage() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [patientAge, setPatientAge] = useState("");
  const [patientGender, setPatientGender] = useState("");
  const [smokingHistory, setSmokingHistory] = useState(false);
  const [smokingYears, setSmokingYears] = useState("");
  const [familyHistory, setFamilyHistory] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState("");
  const router = useRouter();
  const { t } = useI18nStore();
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;
    setError("");
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      if (patientAge) formData.append("patientAge", patientAge);
      if (patientGender) formData.append("patientGender", patientGender);
      formData.append("smokingHistory", String(smokingHistory));
      if (smokingYears) formData.append("smokingYears", smokingYears);
      formData.append("familyHistory", String(familyHistory));
      const result = await uploadScan(formData);
      router.push(`/result/${result.scanId}`);
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: string } } };
      setError(axiosErr.response?.data?.detail || t("up.err"));
    } finally {
      setUploading(false);
    }
  };
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors py-12">
      <main className="max-w-3xl mx-auto px-6 animate-fade-in">
        <h1 className="text-3xl text-slate-900 dark:text-white mb-2">{t("up.title")}</h1>
        <p className="text-slate-500 dark:text-slate-400 mb-8 ">{t("up.subtitle")}</p>
        {error && (
          <div className="mb-6 p-4 rounded bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800/50 text-red-600 dark:text-red-400 text-sm ">
            {error}
          </div>
        )}
        <form onSubmit={handleSubmit} className="space-y-8">
          <UploadZone onFileSelect={setSelectedFile} />
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-colors">
            <h3 className="text-lg text-slate-900 dark:text-white mb-6">{t("up.patient")}</h3>
            <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
              <div>
                <label htmlFor="patientAge" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">{t("up.age")}</label>
                <input
                  id="patientAge"
                  type="number"
                  value={patientAge}
                  onChange={(e) => setPatientAge(e.target.value)}
                  className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all "
                  placeholder="45"
                />
              </div>
              <div>
                <label htmlFor="patientGender" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">{t("up.gender")}</label>
                <select
                  id="patientGender"
                  value={patientGender}
                  onChange={(e) => setPatientGender(e.target.value)}
                  className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all appearance-none"
                >
                  <option value="">{t("up.gender.select")}</option>
                  <option value="male">{t("up.gender.m")}</option>
                  <option value="female">{t("up.gender.f")}</option>
                  <option value="other">{t("up.gender.o")}</option>
                </select>
              </div>
              <div className="flex items-center gap-3 md:col-span-2 bg-slate-50 dark:bg-slate-950 p-4 rounded border border-slate-200 dark:border-slate-800">
                <input
                  id="smokingHistory"
                  type="checkbox"
                  checked={smokingHistory}
                  onChange={(e) => setSmokingHistory(e.target.checked)}
                  className="w-5 h-5 rounded border-slate-300 dark:border-slate-700 text-teal-600 focus:ring-teal-500 bg-white dark:bg-slate-900 transition-colors"
                />
                <label htmlFor="smokingHistory" className="text-sm text-slate-700 dark:text-slate-300">{t("up.smoke")}</label>
              </div>
              {smokingHistory && (
                <div className="md:col-span-2 animate-fade-in">
                  <label htmlFor="smokingYears" className="block text-sm text-slate-700 dark:text-slate-300 mb-2">{t("up.smokeYears")}</label>
                  <input
                    id="smokingYears"
                    type="number"
                    value={smokingYears}
                    onChange={(e) => setSmokingYears(e.target.value)}
                    className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white placeholder-slate-400 focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all "
                    placeholder="10"
                  />
                </div>
              )}
              <div className="flex items-center gap-3 md:col-span-2 bg-slate-50 dark:bg-slate-950 p-4 rounded border border-slate-200 dark:border-slate-800">
                <input
                  id="familyHistory"
                  type="checkbox"
                  checked={familyHistory}
                  onChange={(e) => setFamilyHistory(e.target.checked)}
                  className="w-5 h-5 rounded border-slate-300 dark:border-slate-700 text-teal-600 focus:ring-teal-500 bg-white dark:bg-slate-900 transition-colors"
                />
                <label htmlFor="familyHistory" className="text-sm text-slate-700 dark:text-slate-300">{t("up.family")}</label>
              </div>
            </div>
          </div>
          {uploading && (
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm">
              <div className="flex items-center gap-3 mb-4">
                <div className="w-5 h-5 border-2 border-teal-500/30 border-t-teal-600 dark:border-t-teal-400 rounded animate-spin" />
                <span className="text-slate-700 dark:text-slate-300 text-sm">{t("up.queuing")}</span>
              </div>
              <div className="w-full h-2 rounded bg-slate-100 dark:bg-slate-800 overflow-hidden">
                <div className="h-full rounded bg-teal-600 dark:bg-teal-500 transition-all duration-300" style={{ width: `${uploadProgress}%` }} />
              </div>
            </div>
          )}
          <button
            type="submit"
            disabled={!selectedFile || uploading}
            className="w-full bg-teal-600 hover:bg-teal-700 disabled:bg-slate-300 dark:disabled:bg-slate-800 disabled:text-slate-500 py-4 rounded text-white text-lg disabled:cursor-not-allowed transition-colors shadow-sm"
          >
            {uploading ? t("up.btnLoading") : t("up.btn")}
          </button>
        </form>
      </main>
    </div>
  )
}