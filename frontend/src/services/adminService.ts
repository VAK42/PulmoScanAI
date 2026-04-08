import apiClient from "./apiClient";
import { Plan } from "@/types";
export const getAdminStats = async () => {
  const response = await apiClient.get("/admin/stats");
  return response.data;
};
export const getAdminUsers = async (page: number = 1, limit: number = 20, search: string = "") => {
  const response = await apiClient.get(`/admin/users?page=${page}&limit=${limit}&search=${search}`);
  return response.data;
};
export const deleteAdminUser = async (userId: string): Promise<void> => {
  await apiClient.delete(`/admin/users/${userId}`);
};
export const createAdminUser = async (data: any) => {
  const response = await apiClient.post("/admin/users", data);
  return response.data;
};
export const updateAdminUser = async (userId: string, data: any) => {
  const response = await apiClient.put(`/admin/users/${userId}`, data);
  return response.data;
};
export const getAdminPlans = async (): Promise<Plan[]> => {
  const response = await apiClient.get("/admin/plans");
  return response.data;
};
export const updateAdminPlan = async (planId: string, data: Partial<Plan>): Promise<Plan> => {
  const response = await apiClient.put(`/admin/plans/${planId}`, data);
  return response.data;
};
export const getPublicPlans = async (): Promise<Plan[]> => {
  const response = await apiClient.get("/plans");
  return response.data;
};