import { useCallback, useEffect, useState } from "react";
import { attendanceApi } from "./api";
import type {
  AttendanceCalendar,
  AttendanceRecord,
  AttendanceSummary,
  CourseAttendance,
  MonthlyReport,
  StudentDetails,
} from "./types";

export type AttendanceTab = "course" | "session" | "monthly";

export interface DashboardData {
  summary: AttendanceSummary;
  student: StudentDetails;
  calendar: AttendanceCalendar;
  courses: CourseAttendance[];
  recent: AttendanceRecord[];
  sessions?: AttendanceRecord[];
  monthly?: MonthlyReport;
}

export function useAttendanceDashboard(
  year: number,
  month: number,
  activeTab: AttendanceTab,
) {
  const [data, setData] = useState<DashboardData | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<Error | null>(null);
  const [attempt, setAttempt] = useState(0);

  const retry = useCallback(() => setAttempt((value) => value + 1), []);

  useEffect(() => {
    let active = true;
    setLoading(true);
    setError(null);
    const request = async () => {
      try {
        const [summary, student, calendar, coursePage, recent] = await Promise.all([
          attendanceApi.summary(),
          attendanceApi.me(),
          attendanceApi.calendar(year, month),
          attendanceApi.courses(),
          attendanceApi.recent(),
        ]);
        const next: DashboardData = {
          summary,
          student,
          calendar,
          courses: coursePage.results,
          recent,
        };
        if (activeTab === "session") {
          next.sessions = (await attendanceApi.sessions()).results;
        } else if (activeTab === "monthly") {
          next.monthly = await attendanceApi.monthlyReport(year, month);
        }
        if (active) setData(next);
      } catch (caught) {
        if (active) setError(caught instanceof Error ? caught : new Error("Unable to load attendance."));
      } finally {
        if (active) setLoading(false);
      }
    };
    void request();
    return () => {
      active = false;
    };
  }, [year, month, activeTab, attempt]);

  return { data, loading, error, retry };
}
