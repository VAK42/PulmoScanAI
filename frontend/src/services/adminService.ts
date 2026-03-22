import apiClient from "./apiClient";
export const getAdminStats = async () => {
  const response = await apiClient.get("/admin/stats");
  return response.data;
};
export const getAdminUsers = async (page: number = 1, limit: number = 20, search: string = "") => {
  const response = await apiClient.get(`/admin/users?page=${page}&limit=${limit}&search=${search}`);
  return response.data;
};