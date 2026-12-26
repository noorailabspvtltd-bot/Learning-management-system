import type {
  AttendanceDashboard,
  AttendanceReportRow,
  BatchOption,
  Paginated,
} from "../types/attendance";
import { tokenStorage } from "../auth/tokenStorage";
import api from "./client";

const responseCache = new Map<string, { expires: number; value: unknown }>();

async function cachedGet<T>(key: string, request: () => Promise<T>, ttl = 30_000): Promise<T> {
  // Per login, so the next user on this computer never sees the previous user's data.
  key = `${tokenStorage.getAccess()}:${key}`;
  const cached = responseCache.get(key);
  if (cached && cached.expires > Date.now()) {
    return cached.value as T;
  }
  const value = await request();
  responseCache.set(key, { expires: Date.now() + ttl, value });
  return value;
}

export function getBatches() {
  return cachedGet("attendance:batches", async () => {
    const response = await api.get<Paginated<BatchOption> | BatchOption[]>("/batches/");
    return Array.isArray(response.data) ? response.data : response.data.results;
  });
}

export function getAttendanceDashboard(month: string, batchId: string) {
  const key = `attendance:dashboard:${month}:${batchId}`;
  return cachedGet(key, async () => {
    const response = await api.get<AttendanceDashboard>("/attendance/dashboard", {
      params: { month, batch: batchId || undefined },
    });
    return response.data;
  });
}

export function getAttendanceReport(month: string, batchId: string) {
  const key = `attendance:report:${month}:${batchId}`;
  return cachedGet(key, async () => {
    const response = await api.get<AttendanceReportRow[] | Paginated<AttendanceReportRow>>("/attendance/report", {
      params: { month, batch: batchId || undefined },
    });
    return Array.isArray(response.data) ? response.data : response.data.results;
  });
}

export async function exportAttendance(month: string, batchId: string) {
  const response = await api.get("/attendance/export", {
    params: { month, batch: batchId || undefined },
    responseType: "blob",
  });
  const url = URL.createObjectURL(response.data);
  const link = document.createElement("a");
  link.href = url;
  link.download = `attendance-${month}.xlsx`;
  document.body.appendChild(link);
  link.click();
  link.remove();
  window.setTimeout(() => URL.revokeObjectURL(url), 1000);
}
