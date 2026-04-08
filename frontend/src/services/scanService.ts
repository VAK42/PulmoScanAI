import apiClient from "./apiClient";
import { ScanResult, ScanSummary } from "@/types";
export const uploadScan = async (formData: FormData) => {
  const response = await apiClient.post("/scan/upload", formData, {
    headers: { "Content-Type": "multipart/form-data" }
  });
  return response.data;
};
export const getScanStatus = async (scanId: string) => {
  const response = await apiClient.get(`/scan/${scanId}/status`);
  return response.data;
};
export const getScanResult = async (scanId: string): Promise<ScanResult> => {
  const response = await apiClient.get(`/scan/${scanId}/result`);
  return response.data;
};
export const getScanHistory = async (page: number = 1, limit: number = 20, search: string = "", sortBy: string = "createdAt", sortOrder: string = "desc"): Promise<{ scans: ScanSummary[]; total: number }> => {
  const response = await apiClient.get(`/scan/history?page=${page}&limit=${limit}&search=${search}&sortBy=${sortBy}&sortOrder=${sortOrder}`);
  return response.data;
};
export const deleteScan = async (scanId: string) => {
  const response = await apiClient.delete(`/scan/${scanId}`);
  return response.data;
};
export const getReportPdfUrl = async (scanId: string): Promise<string> => {
  const response = await apiClient.get(`/scan/${scanId}/reportPdf`);
  return response.data;
};
export const downloadReportPdf = async (scanId: string): Promise<Blob> => {
  const response = await apiClient.get(`/scan/${scanId}/reportPdf`, { responseType: "blob" });
  return response.data;
};
export const getLongitudinalChain = async (scanId: string) => {
  const response = await apiClient.get(`/scan/${scanId}/longitudinal`);
  return response.data;
};