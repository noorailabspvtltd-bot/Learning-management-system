import api from './api'
import type {
  AttendanceRecord,
  AttendanceSummary,
  PaginatedResponse,
  Student,
} from '../types/attendance'

export interface AttendanceFilters {
  month?: number
  year?: number
  student?: number
  signal?: AbortSignal
}

export async function getAttendanceSummary({
  month,
  year,
  student,
  signal,
}: AttendanceFilters = {}): Promise<AttendanceSummary> {
  const response = await api.get<AttendanceSummary>('/attendance/summary/', {
    params: { month, year, student },
    signal,
  })
  return response.data
}

export async function getStudents(signal?: AbortSignal): Promise<Student[]> {
  const students: Student[] = []
  let url: string | null = '/students/'
  while (url) {
    const response: import('axios').AxiosResponse<PaginatedResponse<Student>> =
      await api.get<PaginatedResponse<Student>>(url, { signal })
    students.push(...response.data.results)
    url = response.data.next
  }
  return students.filter((student) => student.is_active)
}

export async function bulkMarkAttendance(payload: {
  date: string
  records: Array<{ student: number; status: 'PRESENT' | 'ABSENT'; remarks: string }>
}): Promise<AttendanceRecord[]> {
  const response = await api.post<AttendanceRecord[]>('/attendance/bulk/', payload)
  return response.data
}

export async function getAttendanceHistory({
  month,
  year,
  student,
  status,
  search,
  page,
  signal,
}: AttendanceFilters & {
  status?: 'PRESENT' | 'ABSENT'
  search?: string
  page?: number
}): Promise<PaginatedResponse<AttendanceRecord>> {
  const response = await api.get<PaginatedResponse<AttendanceRecord>>('/attendance/history/', {
    params: { month, year, student, status, search, page },
    signal,
  })
  return response.data
}

export async function downloadAttendanceExport({
  month,
  year,
  student,
  signal,
}: AttendanceFilters = {}): Promise<Blob> {
  const response = await api.get<Blob>('/attendance/export/', {
    params: { month, year, student },
    responseType: 'blob',
    signal,
  })
  return response.data
}
