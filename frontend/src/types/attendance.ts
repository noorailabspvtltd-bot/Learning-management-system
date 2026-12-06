export interface BatchOption {
  id: number;
  name: string;
  batch_code: string;
  status: string;
}

export interface AttendanceDashboard {
  month: string;
  average_attendance: number;
  previous_average: number | null;
  trend: number | null;
  total_students: number;
  present_students: number;
  absent_students: number;
}

export interface AttendanceReportRow {
  id: number;
  name: string;
  classes: number;
  present: number;
  percentage: number;
  previous_percentage: number | null;
  trend: number | null;
}

export interface Paginated<T> {
  count: number;
  next: string | null;
  previous: string | null;
  results: T[];
}
