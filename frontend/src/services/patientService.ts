import apiClient from "./apiClient";
export interface Patient {
  id: string;
  mrn: string;
  nationalId: string;
  fullName: string;
  dateOfBirth: string;
  gender: string;
  smokingHistory: boolean;
  smokingYears: number;
  familyHistory: boolean;
  createdAt: string;
  lastScanDate?: string;
  highestRiskLabel?: string;
}
export interface PatientCreate {
  mrn: string;
  nationalId: string;
  fullName: string;
  dateOfBirth: string;
  gender: string;
  smokingHistory: boolean;
  smokingYears: number;
  familyHistory: boolean;
}
export const getPatients = async (): Promise<Patient[]> => {
  const response = await apiClient.get("/patients");
  return response.data;
};
export const createPatient = async (data: PatientCreate): Promise<Patient> => {
  const response = await apiClient.post("/patients", data);
  return response.data;
};
export const getPatientDetail = async (id: string): Promise<Patient> => {
  const response = await apiClient.get(`/patients/${id}`);
  return response.data;
};
export const deletePatient = async (id: string): Promise<void> => {
  await apiClient.delete(`/patients/${id}`);
};
export const updatePatient = async (id: string, data: Partial<PatientCreate>): Promise<Patient> => {
  const response = await apiClient.put(`/patients/${id}`, data);
  return response.data;
};