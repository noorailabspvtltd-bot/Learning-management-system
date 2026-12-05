import api from './api'
import type { AttendanceDashboard, AttendanceReport } from '../types/attendance'

interface AttendanceFilters {
  batch: number
  month: string
  signal?: AbortSignal
}

const dashboardCache = new Map<string, { expiresAt: number; value: AttendanceDashboard }>()
const reportCache = new Map<string, { expiresAt: number; value: AttendanceReport }>()
const CACHE_TTL_MS = 30_000

function cacheKey(batch: number, month: string) {
  return `${batch}:${month}`
}

function readCache<T>(cache: Map<string, { expiresAt: number; value: T }>, key: string): T | null {
  const cached = cache.get(key)
  if (!cached) return null
  if (cached.expiresAt <= Date.now()) {
    cache.delete(key)
    return null
  }
  return cached.value
}

export async function getAttendanceDashboard({
  batch,
  month,
  signal,
}: AttendanceFilters): Promise<AttendanceDashboard> {
  const key = cacheKey(batch, month)
  const cached = readCache(dashboardCache, key)
  if (cached) return cached
  const response = await api.get<AttendanceDashboard>('/attendance/dashboard/', {
    params: { batch, month },
    signal,
  })
  dashboardCache.set(key, { expiresAt: Date.now() + CACHE_TTL_MS, value: response.data })
  return response.data
}

export async function getAttendanceReport({
  batch,
  month,
  signal,
}: AttendanceFilters): Promise<AttendanceReport> {
  const key = cacheKey(batch, month)
  const cached = readCache(reportCache, key)
  if (cached) return cached
  const response = await api.get<AttendanceReport>('/attendance/report/', {
    params: { batch, month },
    signal,
  })
  reportCache.set(key, { expiresAt: Date.now() + CACHE_TTL_MS, value: response.data })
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
