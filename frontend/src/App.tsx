import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { DashboardLayout } from './layouts/DashboardLayout'
import { MyBatchesPage } from './pages/MyBatchesPage'
import Attendance from './pages/attendance/Attendance'
import MarkAttendance from './pages/attendance/MarkAttendance'
import AttendanceHistory from './pages/attendance/AttendanceHistory'

function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/attendance" element={<Attendance />} />
        <Route path="/attendance/mark" element={<MarkAttendance />} />
        <Route path="/attendance/history" element={<AttendanceHistory />} />
        <Route element={<DashboardLayout />}>
          <Route index element={<Navigate to="/batches" replace />} />
          <Route path="batches" element={<MyBatchesPage />} />
          <Route path="*" element={<Navigate to="/batches" replace />} />
        </Route>
      </Routes>
    </BrowserRouter>
  )
}

export default App
