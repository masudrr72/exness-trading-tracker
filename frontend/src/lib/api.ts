import type { DashboardData, Period, Settings, UploadResult } from "./types";

const BASE = (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000").replace(/\/+$/, "");

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
  }
}

async function request<T>(path: string, apiKey: string, init: RequestInit = {}): Promise<T> {
  const headers: Record<string, string> = { "X-API-Key": apiKey };
  if (typeof init.body === "string") headers["Content-Type"] = "application/json";

  let res: Response;
  try {
    res = await fetch(`${BASE}${path}`, { ...init, headers, cache: "no-store" });
  } catch {
    throw new ApiError(0, "Cannot reach the backend. If it is on Render's free tier it may be waking up; retry in 30 seconds.");
  }
  if (!res.ok) {
    let detail = res.statusText || `HTTP ${res.status}`;
    try {
      const body = await res.json();
      if (typeof body.detail === "string") detail = body.detail;
      else if (body.detail) detail = JSON.stringify(body.detail);
    } catch {
      /* keep default */
    }
    throw new ApiError(res.status, detail);
  }
  return (await res.json()) as T;
}

export const getDashboard = (key: string, period: Period, date: string) =>
  request<DashboardData>(`/api/v1/dashboard?period=${period}&date=${encodeURIComponent(date)}`, key);

export const getSettings = (key: string) => request<Settings>("/api/v1/settings", key);

export const putSettings = (key: string, body: Partial<Settings>) =>
  request<Settings>("/api/v1/settings", key, { method: "PUT", body: JSON.stringify(body) });

export const uploadReport = (key: string, file: File) => {
  const form = new FormData();
  form.append("file", file);
  return request<UploadResult>("/api/v1/upload-report", key, { method: "POST", body: form });
};
