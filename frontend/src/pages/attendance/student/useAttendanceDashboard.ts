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
  const [result, setResult] = useState<{
    key: string;
    data: DashboardData | null;
    error: Error | null;
  }>({ key: "", data: null, error: null });
  const [attempt, setAttempt] = useState(0);

  const retry = useCallback(() => setAttempt((value) => value + 1), []);
  const requestKey = `${year}:${month}:${activeTab}:${attempt}`;

  useEffect(() => {
    let active = true;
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
        if (active) setResult({ key: requestKey, data: next, error: null });
      } catch (caught) {
        if (active) {
          setResult({
            key: requestKey,
            data: null,
            error: caught instanceof Error ? caught : new Error("Unable to load attendance."),
          });
        }
      }
    };
    void request();
    return () => {
      active = false;
    };
  }, [year, month, activeTab, attempt, requestKey]);

  const matchesCurrentRequest = result.key === requestKey;
  return {
    data: matchesCurrentRequest ? result.data : null,
    loading: !matchesCurrentRequest,
    error: matchesCurrentRequest ? result.error : null,
    retry,
  };
}
