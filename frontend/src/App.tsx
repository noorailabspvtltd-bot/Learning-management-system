import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import Attendance from "./pages/attendance/Attendance";
import StudentAttendancePage from "./pages/attendance/student/AttendancePage";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/attendance" element={<Attendance />} />
        <Route path="/attendance/student" element={<StudentAttendancePage />} />
        <Route path="/" element={<Navigate to="/attendance" />} />
      </Routes>
    </BrowserRouter>
  );
}