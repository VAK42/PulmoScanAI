"use client";
import { useRouter, useSearchParams } from "next/navigation";
import { useEffect, useState, Suspense } from "react";
import { getPatients, Patient } from "@/services/patientService";
import { uploadScan } from "@/services/scanService";
import { useI18nStore } from "@/store/i18nStore";
import { useAuthStore } from "@/store/authStore";
import UploadZone from "@/components/uploadZone/UploadZone";
import Link from "next/link";
function UploadContent() {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [scanType, setScanType] = useState<"3d" | "2d">("3d");
  const [patients, setPatients] = useState<Patient[]>([]);
  const [selectedPatientId, setSelectedPatientId] = useState("");
  const [loadingPatients, setLoadingPatients] = useState(true);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState("");
  const [mounted, setMounted] = useState(false);
  const router = useRouter();
  const searchParams = useSearchParams();
  const { t } = useI18nStore();
  const { user } = useAuthStore();
  const has2DAnalysis = user?.features?.includes("2dAnalysis");
  useEffect(() => {
    setMounted(true);
  }, []);
  useEffect(() => {
    if (!mounted) return;
    const fetchPatients = async () => {
      try {
        const data = await getPatients();
        setPatients(data);
        const queryPatientId = searchParams.get("patientId");
        if (queryPatientId && data.some(p => p.id === queryPatientId)) {
          setSelectedPatientId(queryPatientId);
        }
      } catch (err) {
        console.error(err);
      } finally {
        setLoadingPatients(false);
      }
    };
    fetchPatients();
  }, [searchParams, mounted]);
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!selectedFile) return;
    if (!selectedPatientId) {
      setError(t("up.errorSelectPatient"));
      return;
    }
    setError("");
    setUploading(true);
    try {
      const formData = new FormData();
      formData.append("file", selectedFile);
      formData.append("patientId", selectedPatientId);
      formData.append("diagnosticType", scanType);
      const result = await uploadScan(formData);
      router.push(`/result/${result.scanId}`);
    } catch (err: unknown) {
      const axiosErr = err as { response?: { data?: { detail?: string } } };
      setError(axiosErr.response?.data?.detail || t("up.err"));
    } finally {
      setUploading(false);
    }
  };
  if (!mounted) {
    return (
      <div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex items-center justify-center">
        <div className="w-12 h-12 border-4 border-teal-500/30 border-t-teal-600 dark:border-t-teal-400 rounded-full animate-spin" />
      </div>
    )
  }
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors py-12">
      <main className="max-w-3xl mx-auto px-6 animate-fade-in">
        <h1 className="text-3xl md:text-4xl text-slate-900 dark:text-white mb-2 tracking-tight animate-slide-up">{t("up.title")}</h1>
        <p className="text-slate-500 dark:text-slate-400 mb-8 animate-slide-up" style={{ animationDelay: "100ms" }}>{t("up.subtitle")}</p>
        {error && (
          <div className="mb-6 p-4 rounded bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800/50 text-red-600 dark:text-red-400 text-sm">
            {error}
          </div>
        )}
        <form onSubmit={handleSubmit} className="space-y-8">
          <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm transition-all duration-300 animate-slide-up" style={{ animationDelay: "200ms" }}>
            <div className="flex justify-between items-center mb-4">
              <h3 className="text-lg text-slate-900 dark:text-white font-medium">{t("up.patient")}</h3>
              <Link href="/patients" className="text-teal-600 dark:text-teal-400 text-sm hover:underline font-light cursor-pointer transition-colors duration-300">{t("patients.add")}</Link>
            </div>
            {loadingPatients ? (
              <div className="h-12 bg-slate-100 dark:bg-slate-800 animate-pulse rounded" />
            ) : (
              <select
                value={selectedPatientId}
                onChange={(e) => setSelectedPatientId(e.target.value)}
                required
                className="w-full px-4 py-3 rounded bg-slate-50 dark:bg-slate-950 border border-slate-200 dark:border-slate-800 text-slate-900 dark:text-white focus:outline-none focus:border-teal-500 focus:ring-1 focus:ring-teal-500 transition-all duration-300 appearance-none cursor-pointer"
              >
                <option value="">{t("up.selectPatient")}</option>
                {patients.map(p => (
                  <option key={p.id} value={p.id}>{p.fullName} - {p.nationalId}</option>
                ))}
              </select>
            )}
          </div>
          <div className="flex bg-slate-100 dark:bg-slate-800 p-1 rounded w-full animate-slide-up" style={{ animationDelay: "300ms" }}>
            <button
              type="button"
              disabled={!!selectedFile || uploading}
              className={`flex-1 py-3 text-sm font-medium rounded transition-all duration-300 ${scanType === "3d" ? "bg-white dark:bg-slate-900 shadow-sm text-slate-900 dark:text-white" : "text-slate-500 hover:text-slate-700 dark:hover:text-slate-300"} ${(selectedFile || uploading) ? "opacity-50 cursor-not-allowed" : "cursor-pointer"}`}
              onClick={() => setScanType("3d")}
            >
              {t("up.type.3d")}
            </button>
            <button
              type="button"
              disabled={!has2DAnalysis || !!selectedFile || uploading}
              className={`flex-1 py-3 text-sm font-medium rounded transition-all duration-300 ${scanType === "2d" ? "bg-white dark:bg-slate-900 shadow-sm text-slate-900 dark:text-white" : "text-slate-500"} ${(!has2DAnalysis || selectedFile || uploading) ? "opacity-50 cursor-not-allowed" : "cursor-pointer hover:text-slate-700 dark:hover:text-slate-300"}`}
              onClick={() => { if (has2DAnalysis) setScanType("2d"); }}
            >
              {t("up.type.2d")}
            </button>
          </div>
          <UploadZone onFileSelect={setSelectedFile} scanType={scanType} />
          {uploading && (
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded p-6 shadow-sm">
              <div className="flex items-center gap-3 mb-4">
                <div className="w-5 h-5 border-2 border-teal-500/30 border-t-teal-600 dark:border-t-teal-400 rounded-full animate-spin" />
                <span className="text-slate-700 dark:text-slate-300 text-sm">{t("up.queuing")}</span>
              </div>
              <div className="w-full h-2 rounded bg-slate-100 dark:bg-slate-800 overflow-hidden">
                <div className="h-full rounded bg-teal-600 dark:bg-teal-500 transition-all duration-300" style={{ width: `${uploadProgress}%` }} />
              </div>
            </div>
          )}
          <button
            type="submit"
            disabled={!selectedFile || uploading || !selectedPatientId}
            className={`w-full flex items-center justify-center gap-2 py-4 rounded-lg border border-slate-200 dark:border-slate-800 text-slate-700 dark:text-slate-300 hover:text-slate-900 dark:hover:text-white hover:border-teal-500/50 hover:bg-teal-500/10 transition-all duration-300 active:scale-[0.98] animate-slide-up ${(!selectedFile || uploading || !selectedPatientId) ? "cursor-not-allowed" : "cursor-pointer"}`}
            style={{ animationDelay: "400ms" }}
          >
            {uploading ? t("up.btnLoading") : t("up.btn")}
          </button>
        </form>
      </main>
    </div>
  )
}

export default function UploadPage() {
  return (
    <Suspense fallback={
      <div className="min-h-screen bg-slate-50 dark:bg-slate-950 flex items-center justify-center">
        <div className="w-12 h-12 border-4 border-teal-500/30 border-t-teal-600 dark:border-t-teal-400 rounded-full animate-spin" />
      </div>
    }>
      <UploadContent />
    </Suspense>
  )
}