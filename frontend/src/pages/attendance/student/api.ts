import axios from "axios";
import client from "../../../api/client";
import type {
  AttendanceCalendar,
  AttendanceRecord,
  AttendanceSummary,
  CourseAttendance,
  MonthlyReport,
  Paginated,
  StudentDetails,
} from "./types";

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

// Turns an axios error into an ApiError so the page can check the HTTP status.
function toApiError(error: unknown): ApiError {
  if (axios.isAxiosError(error)) {
    const status = error.response?.status ?? 0;
    const data: unknown = error.response?.data;
    const detail =
      data && typeof data === "object" && "detail" in data ? String(data.detail) : null;
    return new ApiError(detail ?? `Request failed (${status || "network error"})`, status);
  }
  return new ApiError(error instanceof Error ? error.message : "Request failed", 0);
}

// Uses the shared client, so the request carries the logged-in user's token.
async function get<T>(path: string): Promise<T> {
  try {
    const response = await client.get<T>(path);
    return response.data;
  } catch (error) {
    throw toApiError(error);
  }
}

function monthParams(year: number, month: number) {
  return `year=${year}&month=${month}`;
}

export const attendanceApi = {
  summary: () => get<AttendanceSummary>("/attendance/summary/"),
  me: () => get<StudentDetails>("/attendance/profile/"),
  calendar: (year: number, month: number) =>
    get<AttendanceCalendar>(`/attendance/calendar/?${monthParams(year, month)}`),
  courses: () =>
    get<Paginated<CourseAttendance>>("/attendance/coursewise/?page_size=100"),
  sessions: () =>
    get<Paginated<AttendanceRecord>>("/attendance/session-wise/?page_size=25"),
  recent: () => get<AttendanceRecord[]>("/attendance/recent/?limit=5"),
  monthlyReport: (year: number, month: number) =>
    get<MonthlyReport>(`/attendance/monthly-report/?${monthParams(year, month)}`),
  export: async (format: "csv" | "xlsx" | "pdf", year: number, month: number) => {
    let blob: Blob;
    try {
      const response = await client.get<Blob>(
        `/attendance/student-export/?format=${format}&${monthParams(year, month)}`,
        { responseType: "blob" },
      );
      blob = response.data;
    } catch (error) {
      throw toApiError(error);
    }
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `attendance-report.${format}`;
    anchor.click();
    URL.revokeObjectURL(url);
  },
};
