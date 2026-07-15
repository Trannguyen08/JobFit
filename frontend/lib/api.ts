import axios from "axios";
import type { AuthResponse, Session, JobPosting, JobSource } from "./types";

const DJANGO_URL = process.env.NEXT_PUBLIC_DJANGO_API_URL || "http://localhost:8000";

const api = axios.create({
  baseURL: DJANGO_URL,
  headers: { "Content-Type": "application/json" },
});

// Attach JWT token to every request
api.interceptors.request.use((config) => {
  if (typeof window !== "undefined") {
    const token = localStorage.getItem("access_token");
    if (token) config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// Auto-refresh on 401
api.interceptors.response.use(
  (res) => res,
  async (error) => {
    if (error.response?.status === 401 && typeof window !== "undefined") {
      const refresh = localStorage.getItem("refresh_token");
      if (refresh) {
        try {
          const { data } = await axios.post(`${DJANGO_URL}/api/auth/token/refresh/`, { refresh });
          localStorage.setItem("access_token", data.access);
          error.config.headers.Authorization = `Bearer ${data.access}`;
          return api(error.config);
        } catch {
          localStorage.removeItem("access_token");
          localStorage.removeItem("refresh_token");
          window.location.href = "/login";
        }
      }
    }
    return Promise.reject(error);
  }
);

// ── Auth ──────────────────────────────────────────────────────────────────

export const authApi = {
  register: (email: string, password: string, password_confirm: string, full_name = "") =>
    api.post<AuthResponse>("/api/auth/register/", { email, password, password_confirm, full_name }),

  login: (email: string, password: string) =>
    api.post<AuthResponse>("/api/auth/login/", { email, password }),

  me: () => api.get("/api/auth/me/"),

  logout: (refresh: string) => api.post("/api/auth/logout/", { refresh }),
};

// ── Sessions ──────────────────────────────────────────────────────────────

export const sessionApi = {
  list: () => api.get<Session[]>("/api/sessions/"),

  get: (id: string) => api.get<Session>(`/api/sessions/${id}/`),

  create: (formData: FormData) =>
    api.post<Session>("/api/sessions/", formData, {
      headers: { "Content-Type": "multipart/form-data" },
    }),

  delete: (id: string) => api.delete(`/api/sessions/${id}/`),

  results: (id: string) => api.get<JobPosting[]>(`/api/sessions/${id}/results/`),

  statusDetail: (id: string) => api.get(`/api/sessions/${id}/status_detail/`),
};

// ── Job Sources ───────────────────────────────────────────────────────────

export const jobSourceApi = {
  list: () => api.get<JobSource[]>("/api/job-sources/"),
  toggle: (id: number) => api.post(`/api/job-sources/${id}/toggle/`),
};

export default api;
