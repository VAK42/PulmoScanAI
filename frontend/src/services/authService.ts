import apiClient from "./apiClient";
import { TokenResponse } from "@/types";
export const register = async (data: { email: string; password: string; fullName: string }): Promise<TokenResponse> => {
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