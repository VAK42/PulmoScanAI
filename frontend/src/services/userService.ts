import apiClient from "./apiClient";
import { User, UsageInfo } from "@/types";
export const getProfile = async (): Promise<User> => {
  const response = await apiClient.get("/user/profile");
  return response.data;
};
export const updateProfile = async (data: { fullName: string }): Promise<User> => {
  const response = await apiClient.put("/user/profile", data);
  return response.data;
};
export const changePassword = async (data: { oldPassword: string; newPassword: string }) => {
  const response = await apiClient.post("/user/changePassword", data);
  return response.data;
};
export const getUsage = async (): Promise<UsageInfo> => {
  const response = await apiClient.get("/user/usage");
  return response.data;
};
export const deleteProfile = async (): Promise<void> => {
  await apiClient.delete("/user/profile");
};