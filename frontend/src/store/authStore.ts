import { create } from "zustand";
import { User } from "@/types";
import axios from "axios";
interface AuthState {
  accessToken: string | null;
  refreshToken: string | null;
  user: User | null;
  isAuthenticated: boolean;
  setTokens: (accessToken: string, refreshToken: string) => void;
  setUser: (user: User) => void;
  logout: () => void;
  hydrate: () => Promise<void>;
}
export const useAuthStore = create<AuthState>((set, get) => ({
  accessToken: null,
  refreshToken: null,
  user: null,
  isAuthenticated: false,
  setTokens: (accessToken: string, refreshToken: string) => {
    if (typeof window !== "undefined") {
      document.cookie = "accessToken=" + accessToken + "; Path=/; SameSite=Lax";
      document.cookie = "refreshToken=" + refreshToken + "; Path=/; SameSite=Lax";
    }
    set({ accessToken, refreshToken, isAuthenticated: true });
  },
  setUser: (user: User) => {
    if (typeof window !== "undefined") {
      document.cookie = "userRole=" + user.role + "; Path=/; SameSite=Lax";
    }
    set({ user });
  },
  logout: () => {
    if (typeof window !== "undefined") {
      document.cookie = "accessToken=; Path=/; Expires=Thu, 01 Jan 1970 00:00:00 GMT";
      document.cookie = "refreshToken=; Path=/; Expires=Thu, 01 Jan 1970 00:00:00 GMT";
      document.cookie = "userRole=; Path=/; Expires=Thu, 01 Jan 1970 00:00:00 GMT";
    }
    set({ accessToken: null, refreshToken: null, user: null, isAuthenticated: false });
  },
  hydrate: async () => {
    if (typeof window !== "undefined") {
      const getC = (n: string) => document.cookie.match("(^|;)\\s*" + n + "=([^;]*)")?.pop() || null;
      const at = getC("accessToken");
      const rt = getC("refreshToken");
      const ur = getC("userRole");
      if (at && rt) {
        set({ accessToken: at, refreshToken: rt, isAuthenticated: true });
        if (!get().user) {
          try {
            const baseUrl = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000";
            const res = await axios.get(`${baseUrl}/user/profile`, { 
              headers: { Authorization: `Bearer ${at}` } 
            });
            set({ user: res.data });
          } catch {
            set({ user: ur ? { role: ur } as User : null });
          }
        }
      }
    }
  }
}))