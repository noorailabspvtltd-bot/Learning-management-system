import api from './api'
import type { AttendanceDashboard, AttendanceReport } from '../types/attendance'

interface AttendanceFilters {
  batch: number
  month: string
  signal?: AbortSignal
}

export async function getAttendanceDashboard({
  batch,
  month,
  signal,
}: AttendanceFilters): Promise<AttendanceDashboard> {
  const response = await api.get<AttendanceDashboard>('/attendance/dashboard/', {
    params: { batch, month },
    signal,
  })
  return response.data
}

export async function getAttendanceReport({
  batch,
  month,
  signal,
}: AttendanceFilters): Promise<AttendanceReport> {
  const response = await api.get<AttendanceReport>('/attendance/report/', {
    params: { batch, month },
    signal,
  })
  return response.data
}

export async function downloadAttendanceExport({
  batch,
  month,
  signal,
}: AttendanceFilters): Promise<Blob> {
  const response = await api.get<Blob>('/attendance/export/', {
    params: { batch, month },
    responseType: 'blob',
    signal,
  })
  return response.data
}
