export interface AttendanceDashboard {
  average_attendance: number
  previous_average_attendance: number
  attendance_trend: number
  total_students: number
  present_students: number
  absent_students: number
}

export interface AttendanceReportStudent {
  id: number
  name: string
  classes: number
  present: number
  absent: number
  attendance_percentage: number
}

export interface AttendanceReport {
  batch: {
    id: number
    name: string
    batch_code: string
  }
  month: string
  total_sessions: number
  students: AttendanceReportStudent[]
}
