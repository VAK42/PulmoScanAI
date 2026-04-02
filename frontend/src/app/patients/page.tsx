"use client";
import Link from "next/link";
import { Search, Plus, User, Calendar, Fingerprint, Activity, MoreVertical, Trash2, Edit2, Play } from "lucide-react";
import { useEffect, useState } from "react";
import { getPatients, createPatient, deletePatient, updatePatient, Patient, PatientCreate } from "@/services/patientService";
import { formatDateShort } from "@/utils/formatters";
import { useI18nStore } from "@/store/i18nStore";
export default function PatientsPage() {
  const { t, lang } = useI18nStore();
  const [patients, setPatients] = useState<Patient[]>([]);
  const [loading, setLoading] = useState(true);
  const [search, setSearch] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [editingId, setEditingId] = useState<string | null>(null);
  const [formData, setFormData] = useState<PatientCreate>({
    mrn: "",
    nationalId: "",
    fullName: "",
    dateOfBirth: "",
    gender: "Male",
    smokingHistory: false,
    smokingYears: 0,
    familyHistory: false
  });
  useEffect(() => {
    fetchPatients();
  }, []);
  const fetchPatients = async () => {
    try {
      const data = await getPatients();
      setPatients(data);
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  };
  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    try {
      if (editingId) {
        await updatePatient(editingId, formData);
      } else {
        await createPatient(formData);
      }
      setShowModal(false);
      setEditingId(null);
      setFormData({
        mrn: "",
        nationalId: "",
        fullName: "",
        dateOfBirth: "",
        gender: "Male",
        smokingHistory: false,
        smokingYears: 0,
        familyHistory: false
      });
      fetchPatients();
    } catch (err) {
      alert(t("admin.users.actionFail"));
    }
  };
  const handleEdit = (p: Patient) => {
    setEditingId(p.id);
    setFormData({
      mrn: p.mrn,
      nationalId: p.nationalId,
      fullName: p.fullName,
      dateOfBirth: p.dateOfBirth.split("T")[0],
      gender: p.gender,
      smokingHistory: p.smokingHistory,
      smokingYears: p.smokingYears,
      familyHistory: p.familyHistory
    });
    setShowModal(true);
  };
  const handleDelete = async (id: string) => {
    if (confirm(t("plan.delConfirm"))) {
      try {
        await deletePatient(id);
        setPatients(patients.filter(p => p.id !== id));
      } catch (err) {
        alert(t("admin.users.actionFail"));
      }
    }
  };
  const filteredPatients = patients.filter(p => 
    p.fullName.toLowerCase().includes(search.toLowerCase()) || 
    p.mrn.toLowerCase().includes(search.toLowerCase()) ||
    p.nationalId.toLowerCase().includes(search.toLowerCase())
  );
  if (loading) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-slate-50 dark:bg-slate-950 transition-colors">
        <div className="w-12 h-12 border border-teal-500/30 border-t-teal-600 dark:border-teal-400/30 dark:border-t-teal-400 rounded-full animate-spin" />
      </div>
    );
  }
  const btnBase = "flex items-center justify-center border transition-all cursor-pointer rounded text-sm disabled:opacity-50";
  const btnOutline = `${btnBase} border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:border-teal-500/50 hover:bg-teal-500/10`;
  const btnGhost = `${btnBase} border-transparent text-slate-400 hover:text-teal-600 dark:hover:text-teal-400 hover:bg-teal-50 dark:hover:bg-teal-900/20`;
  const btnRed = `${btnBase} border-transparent text-slate-400 hover:text-red-500 hover:bg-red-50 dark:hover:bg-red-900/20`;
  return (
    <div className="min-h-screen bg-slate-50 dark:bg-slate-950 transition-colors text-slate-900 dark:text-slate-100">
      <main className="max-w-7xl mx-auto px-6 py-8 space-y-8 animate-fade-in">
        <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-6">
          <div>
            <h1 className="text-3xl font-light tracking-tight">{t("patients.title")}</h1>
            <p className="text-slate-500 dark:text-slate-400 mt-1 font-light">{t("patients.subtitle")}</p>
          </div>
          <button 
            onClick={() => setShowModal(true)}
            className={`${btnOutline} px-6 py-3 gap-2`}
          >
            <Plus className="w-5 h-5" />
            {t("patients.add")}
          </button>
        </div>
        <div className="relative">
          <Search className="absolute left-4 top-1/2 -translate-y-1/2 w-4 h-4 text-slate-400" />
          <input 
            type="text"
            placeholder={t("patients.search")}
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded pl-10 pr-4 py-2 focus:border-teal-500 outline-none transition-all text-sm font-light shadow-sm"
          />
        </div>
        <div className="grid grid-cols-1 gap-4">
          {filteredPatients.length === 0 ? (
            <div className="bg-white dark:bg-slate-900 border border-slate-200 dark:border-slate-800 rounded py-24 text-center shadow-sm">
              <User className="w-16 h-16 text-slate-300 dark:text-slate-700 mx-auto mb-4" strokeWidth={1} />
              <p className="text-slate-500 dark:text-slate-400 font-light text-xl">{t("patients.noData")}</p>
            </div>
          ) : (
            <div className="overflow-hidden border border-slate-200 dark:border-slate-800 rounded bg-white dark:bg-slate-900 shadow-sm transition-colors">
              <table className="w-full text-left text-sm">
                <thead>
                  <tr className="text-slate-500 dark:text-slate-400 border-b border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-900/50">
                    <th className="px-6 py-5 font-normal tracking-tight">
                      <div className="flex items-center gap-2">
                        <User className="w-4 h-4" />
                        {t("patients.name")}
                      </div>
                    </th>
                    <th className="px-6 py-5 font-normal tracking-tight">
                      <div className="flex items-center gap-2">
                        <Fingerprint className="w-4 h-4" />
                        {t("patients.mrn")}
                      </div>
                    </th>
                    <th className="px-6 py-5 font-normal tracking-tight">
                      <div className="flex items-center gap-2">
                        <Calendar className="w-4 h-4" />
                        {t("patients.dob")}
                      </div>
                    </th>
                    <th className="px-6 py-5 font-normal tracking-tight">
                      <div className="flex items-center gap-2">
                        <Activity className="w-4 h-4" />
                        {t("patients.lastScan")}
                      </div>
                    </th>
                    <th className="px-6 py-5 font-normal tracking-tight">
                      <div className="flex items-center gap-2">
                        <Activity className="w-4 h-4" />
                        {t("patients.risk")}
                      </div>
                    </th>
                    <th className="px-6 py-5 font-normal tracking-tight text-right">{t("patients.actions")}</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800/50">
                  {filteredPatients.map(patient => (
                    <tr key={patient.id} className="hover:bg-slate-50/80 dark:hover:bg-slate-800/50 transition-colors group">
                      <td className="px-6 py-6">
                        <div className="flex items-center gap-3">
                          <div className="w-10 h-10 rounded bg-teal-50 dark:bg-teal-900/20 border border-teal-100 dark:border-teal-500/20 flex items-center justify-center">
                            <span className="text-teal-600 dark:text-teal-400 font-medium">{patient.fullName.charAt(0)}</span>
                          </div>
                          <div>
                            <div className="font-medium text-slate-900 dark:text-white">{patient.fullName}</div>
                            <div className="text-slate-500 dark:text-slate-400 text-xs font-light">{patient.gender} • {t("patients.nationalId")}: {patient.nationalId}</div>
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-6 text-slate-600 dark:text-slate-400 font-mono text-sm">{patient.mrn}</td>
                      <td className="px-6 py-6 text-slate-500 font-light italic">{formatDateShort(patient.dateOfBirth)}</td>
                      <td className="px-6 py-6 text-slate-500 font-light italic">{patient.lastScanDate ? formatDateShort(patient.lastScanDate) : "—"}</td>
                      <td className="px-6 py-6">
                        {patient.highestRiskLabel ? (
                          <div className="flex items-center gap-2">
                            <span className={`px-3 py-1 rounded text-[10px] font-medium border capitalize ${
                              ["high", "malignant", "cancer"].includes(patient.highestRiskLabel.toLowerCase()) ? "bg-red-50 text-red-600 border-red-100 dark:bg-red-500/10 dark:text-red-400 dark:border-red-500/20" :
                              ["medium", "suspicious"].includes(patient.highestRiskLabel.toLowerCase()) ? "bg-amber-50 text-amber-600 border-amber-100 dark:bg-amber-500/10 dark:text-amber-400 dark:border-amber-500/20" :
                              "bg-emerald-50 text-emerald-600 border-emerald-100 dark:bg-emerald-500/10 dark:text-emerald-400 dark:border-emerald-500/20"
                            }`}>
                              {patient.highestRiskLabel}
                            </span>
                          </div>
                        ) : <span className="text-slate-600">—</span>}
                      </td>
                      <td className="px-6 py-6 text-right">
                        <div className="flex items-center justify-end gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                          <Link 
                            href={`/upload?patientId=${patient.id}`}
                            className={`${btnGhost} p-2`}
                            title={t("patients.newScan")}
                          >
                            <Play className="w-4 h-4 fill-current" />
                          </Link>
                          <button 
                            onClick={() => handleEdit(patient)}
                            className={`${btnGhost} p-2`}
                          >
                            <Edit2 className="w-4 h-4" />
                          </button>
                          <button 
                            onClick={() => handleDelete(patient.id)}
                            className={`${btnRed} p-2`}
                          >
                            <Trash2 className="w-4 h-4" />
                          </button>
                          <MoreVertical className="w-4 h-4 text-slate-300 dark:text-slate-700" />
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </main>
      {showModal && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center p-4 bg-slate-950/60 backdrop-blur-sm animate-fade-in shadow-2xl">
          <div className="bg-white dark:bg-slate-900 w-full max-w-2xl rounded shadow-2xl overflow-hidden border border-slate-200 dark:border-slate-800 animate-fade-in">
            <div className="p-8 border-b border-slate-100 dark:border-slate-800 shadow-sm flex justify-between items-center bg-slate-50/50 dark:bg-slate-900/50">
              <h2 className="text-xl font-light tracking-tight">{editingId ? t("patients.form.edit") : t("patients.form.title")}</h2>
              <button onClick={() => { setShowModal(false); setEditingId(null); }} className="p-2 hover:bg-slate-200 dark:hover:bg-slate-800 rounded transition-colors cursor-pointer text-slate-500 hover:rotate-90 duration-200 text-2xl font-light">×</button>
            </div>
            <form onSubmit={handleSubmit} className="p-8 space-y-6 overflow-y-auto max-h-[80vh]">
              <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
                <div className="space-y-2">
                  <label className="text-xs text-slate-500 tracking-tight flex items-center gap-2">
                    <User className="w-3.5 h-3.5" />
                    {t("patients.name")}
                  </label>
                  <input 
                    required
                    type="text"
                    value={formData.fullName}
                    onChange={(e) => setFormData({...formData, fullName: e.target.value})}
                    placeholder={t("patients.ph.name")}
                    className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 outline-none focus:border-teal-500 transition-colors shadow-inner"
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-xs text-slate-500 tracking-tight flex items-center gap-2">
                    <Fingerprint className="w-3.5 h-3.5" />
                    {t("patients.mrn")}
                  </label>
                  <input 
                    required
                    type="text"
                    value={formData.mrn}
                    onChange={(e) => setFormData({...formData, mrn: e.target.value})}
                    placeholder={t("patients.ph.mrn")}
                    className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 outline-none focus:border-teal-500 transition-colors shadow-inner"
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-xs text-slate-500 tracking-tight flex items-center gap-2">
                    <Fingerprint className="w-3.5 h-3.5" />
                    {t("patients.nationalId")}
                  </label>
                  <input 
                    required
                    type="text"
                    value={formData.nationalId}
                    onChange={(e) => setFormData({...formData, nationalId: e.target.value})}
                    placeholder={t("patients.ph.nationalId")}
                    className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 outline-none focus:border-teal-500 transition-colors shadow-inner"
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-xs text-slate-500 dark:text-slate-400 mb-2 px-1 flex items-center gap-2">
                    <Calendar className="w-3.5 h-3.5" />
                    {t("patients.dob")}
                  </label>
                  <input 
                    required
                    type="date"
                    value={formData.dateOfBirth}
                    onChange={(e) => setFormData({...formData, dateOfBirth: e.target.value})}
                    className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 outline-none focus:border-teal-500 transition-colors shadow-inner"
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-xs text-slate-500 dark:text-slate-400 mb-2 px-1 flex items-center gap-2">
                    <User className="w-3.5 h-3.5" />
                    {t("patients.gender")}
                  </label>
                  <select 
                    value={formData.gender}
                    onChange={(e) => setFormData({...formData, gender: e.target.value})}
                    className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 outline-none focus:border-teal-500 transition-colors appearance-none cursor-pointer"
                  >
                    <option value="Male">{t("up.gender.m")}</option>
                    <option value="Female">{t("up.gender.f")}</option>
                    <option value="Other">{t("up.gender.o")}</option>
                  </select>
                </div>
                <div className="space-y-2">
                  <label className="text-xs text-slate-500 dark:text-slate-400 mb-2 px-1 flex items-center gap-2">
                    <Activity className="w-3.5 h-3.5" />
                    {t("up.smokeYears")}
                  </label>
                   <input 
                    type="number"
                    value={formData.smokingYears}
                    onChange={(e) => setFormData({...formData, smokingYears: parseInt(e.target.value) || 0})}
                    className="w-full bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded px-4 py-3 outline-none focus:border-teal-500 transition-colors shadow-inner"
                  />
                </div>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                <label className="flex items-center gap-3 p-4 bg-slate-50 dark:bg-slate-800/50 rounded border border-slate-100 dark:border-slate-800 group cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors text-sm">
                  <input 
                    type="checkbox"
                    checked={formData.smokingHistory}
                    onChange={(e) => setFormData({...formData, smokingHistory: e.target.checked})}
                    className="w-5 h-5 accent-teal-600 rounded cursor-pointer"
                  />
                  <span className="text-slate-700 dark:text-slate-200 cursor-pointer select-none font-light">{t("up.smoke")}</span>
                </label>
                <label className="flex items-center gap-3 p-4 bg-slate-50 dark:bg-slate-800/50 rounded border border-slate-100 dark:border-slate-800 group cursor-pointer hover:bg-slate-100 dark:hover:bg-slate-800 transition-colors text-sm">
                  <input 
                    type="checkbox"
                    checked={formData.familyHistory}
                    onChange={(e) => setFormData({...formData, familyHistory: e.target.checked})}
                    className="w-5 h-5 accent-teal-600 rounded cursor-pointer"
                  />
                  <span className="text-slate-700 dark:text-slate-200 cursor-pointer select-none font-light">{t("up.family")}</span>
                </label>
              </div>
              <div className="pt-2 flex gap-3">
                <button 
                  type="submit"
                  className={`${btnOutline} flex-1 py-3`}
                >
                  {t("patients.form.save")}
                </button>
                <button 
                  type="button" 
                  onClick={() => { setShowModal(false); setEditingId(null); }}
                  className={`${btnOutline} flex-1 py-3`}
                >
                  {t("admin.plans.cancel")}
                </button>
              </div>
            </form>
          </div>
        </div>
      )}
    </div>
  )
}