import type {
  AttendanceCalendar,
  AttendanceRecord,
  AttendanceSummary,
  CourseAttendance,
  MonthlyReport,
  Paginated,
  StudentDetails,
} from "./types";

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? "/api";

export class ApiError extends Error {
  readonly status: number;

  constructor(
    message: string,
    status: number,
  ) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    ...init,
    credentials: "include",
    headers: {
      ...(init?.body ? { "Content-Type": "application/json" } : {}),
      ...init?.headers,
    },
  });
  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    try {
      const body: unknown = await response.json();
      if (typeof body === "object" && body !== null && "detail" in body) {
        message = String(body.detail);
      }
    } catch {
      // Keep the HTTP status message if the response isn't JSON.
    }
    throw new ApiError(message, response.status);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

function monthParams(year: number, month: number) {
  return `year=${year}&month=${month}`;
}

export const attendanceApi = {
  summary: () => request<AttendanceSummary>("/attendance/summary/"),
  me: () => request<StudentDetails>("/attendance/auth/me/"),
  calendar: (year: number, month: number) =>
    request<AttendanceCalendar>(`/attendance/calendar/?${monthParams(year, month)}`),
  courses: () =>
    request<Paginated<CourseAttendance>>("/attendance/coursewise/?page_size=100"),
  sessions: () =>
    request<Paginated<AttendanceRecord>>("/attendance/session-wise/?page_size=25"),
  recent: () => request<AttendanceRecord[]>("/attendance/recent/?limit=5"),
  monthlyReport: (year: number, month: number) =>
    request<MonthlyReport>(`/attendance/monthly-report/?${monthParams(year, month)}`),
  login: async (username: string, password: string) => {
    const csrf = await request<{ csrfToken: string }>("/attendance/auth/csrf/");
    return request<{ detail: string }>("/attendance/auth/login/", {
      method: "POST",
      headers: { "X-CSRFToken": csrf.csrfToken },
      body: JSON.stringify({ username, password }),
    });
  },
  export: async (format: "csv" | "xlsx" | "pdf", year: number, month: number) => {
    const response = await fetch(
      `${API_BASE}/attendance/export/?format=${format}&${monthParams(year, month)}`,
      { credentials: "include" },
    );
    if (!response.ok) {
      throw new ApiError(`Export failed (${response.status})`, response.status);
    }
    const blob = await response.blob();
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `attendance-report.${format}`;
    anchor.click();
    URL.revokeObjectURL(url);
  },
};
