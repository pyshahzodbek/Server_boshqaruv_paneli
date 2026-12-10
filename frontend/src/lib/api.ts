import axios from "axios";

export const api = axios.create({
  baseURL: "/api",
  withCredentials: true,
  xsrfCookieName: "csrftoken",
  xsrfHeaderName: "X-CSRFToken",
});

export async function ensureCsrf() {
  await api.get("/auth/csrf/");
}

export function getApiError(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const data = err.response?.data as any;
    if (data?.detail) {
      if (Array.isArray(data.detail)) return data.detail.join(", ");
      if (typeof data.detail === "object") return JSON.stringify(data.detail);
      return String(data.detail);
    }
    if (data?.code) return String(data.code);
    return err.message;
  }
  return "Kutilmagan xatolik.";
}
