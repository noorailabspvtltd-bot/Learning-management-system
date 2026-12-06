import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import StudentList from "./pages/students/StudentList";
import StudentForm from "./pages/students/StudentForm";
import StudentDetails from "./pages/students/StudentDetails";
import Attendance from "./pages/attendance/Attendance";
import StudentAttendancePage from "./pages/attendance/student/AttendancePage";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/attendance" element={<Attendance />} />
        <Route path="/attendance/student" element={<StudentAttendancePage />} />
        <Route path="/" element={<Navigate to="/students" />} />
        <Route path="/students" element={<StudentList />} />
        <Route path="/students/new" element={<StudentForm />} />
        <Route path="/students/:id" element={<StudentDetails />} />
        <Route path="/students/:id/edit" element={<StudentForm />} />
      </Routes>
    </BrowserRouter>
  );
}