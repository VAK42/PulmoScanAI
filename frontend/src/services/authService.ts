import apiClient from "./apiClient";
import { TokenResponse } from "@/types";
export const requestRegisterCode = async (email: string): Promise<void> => {
  await apiClient.post("/auth/requestRegisterCode", { email });
};
export const register = async (data: { email: string; password: string; fullName: string; code: string }): Promise<TokenResponse> => {
  const response = await apiClient.post("/auth/register", data);
  return response.data;
};
export const login = async (data: { email: string; password: string }): Promise<TokenResponse> => {
  const response = await apiClient.post("/auth/login", data);
  return response.data;
};
export const refresh = async (refreshToken: string): Promise<TokenResponse> => {
  const response = await apiClient.post("/auth/refresh", { refreshToken });
  return response.data;
};
export const requestResetCode = async (email: string): Promise<void> => {
  await apiClient.post("/auth/requestResetCode", { email });
};
export const resetPassword = async (data: { email: string; code: string; newPassword: string }): Promise<void> => {
  await apiClient.post("/auth/resetPassword", data);
};