export type AttendanceStatus = "present" | "late" | "absent" | "excused";
export type CalendarStatus = AttendanceStatus | "no_class" | "unmarked" | "scheduled";

export interface AttendanceSummary {
  total_classes: number;
  classes_attended: number;
  present_count: number;
  late_count: number;
  absent_count: number;
  excused_count?: number;
  attendance_percentage: number;
}

export interface StudentDetails {
  name: string;
  student_number: string;
}

export interface CalendarDay {
  date: string;
  status: CalendarStatus;
}

export interface AttendanceCalendar {
  year: number;
  month: number;
  days: CalendarDay[];
}

export interface CourseAttendance {
  id: number;
  name: string;
  code: string;
  total_classes: number;
  present_count: number;
  late_count: number;
  absent_count: number;
  attendance_percentage: number;
}

export interface AttendanceRecord {
  id: number;
  date: string;
  status: AttendanceStatus;
  status_display: string;
  remarks: string;
  session: number;
  session_name: string;
  course_name: string;
  course_code: string;
  starts_at: string | null;
  ends_at: string | null;
  duration_minutes: number;
  created_at: string;
}

export interface MonthlyReport {
  year: number;
  month: number;
  total_classes: number;
  present_count: number;
  late_count: number;
  absent_count: number;
  attendance_percentage: number;
  previous_month: {
    year: number;
    month: number;
    total_classes: number;
    attendance_percentage: number;
  };
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}
