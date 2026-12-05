export interface AttendanceSummary {
  average_attendance: number
  total_students: number
  present_students: number
  absent_students: number
  students: AttendanceReportStudent[]
}

export interface AttendanceReportStudent {
  id: number
  name: string
  classes: number
  present: number
  absent: number
  attendance_percentage: number
}

export interface AttendanceRecord {
  id: number
  student: number
  student_name: string
  date: string
  status: 'PRESENT' | 'ABSENT'
  remarks: string
  marked_by: number | null
  marked_by_name: string | null
  created_at: string
  updated_at: string
}

export interface Student {
  id: number
  first_name: string
  last_name: string
  email: string
  is_active: boolean
}

export interface PaginatedResponse<T> {
  count: number
  next: string | null
  previous: string | null
  results: T[]
}
