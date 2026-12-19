import { BrowserRouter, Navigate, Route, Routes } from "react-router-dom";
import { DashboardLayout } from "./layouts/DashboardLayout";
import { MyBatchesPage } from "./pages/MyBatchesPage";
import StudentList from "./pages/students/StudentList";
import StudentForm from "./pages/students/StudentForm";
import StudentDetails from "./pages/students/StudentDetails";
import AssignmentList from "./pages/assignments/AssignmentList";
import AssignmentForm from "./pages/assignments/AssignmentForm";
import AssignmentSubmissions from "./pages/assignments/AssignmentSubmissions";
import StudentAssignments from "./pages/assignments/StudentAssignments";
import AssessmentList from "./pages/assessments/AssessmentList";
import Attendance from "./pages/attendance/Attendance";
import StudentAttendancePage from "./pages/attendance/student/AttendancePage";
import CourseManagement from "./modules/course-management/CourseManagement";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/students" />} />

        {/* Student management */}
        <Route path="/students" element={<StudentList />} />
        <Route path="/students/new" element={<StudentForm />} />
        <Route path="/students/:id" element={<StudentDetails />} />
        <Route path="/assignments" element={<AssignmentList />} />
        <Route path="/assignments/new" element={<AssignmentForm />} />
        <Route path="/assignments/:id/edit" element={<AssignmentForm />} />
        <Route
          path="/assignments/:id/submissions"
          element={<AssignmentSubmissions />}
        />
        <Route path="/student/assignments" element={<StudentAssignments />} />
        <Route path="/assessments" element={<AssessmentList />} />
        <Route path="/students/:id/edit" element={<StudentForm />} />

        {/* Course management */}
        <Route path="/courses" element={<CourseManagement />} />

        {/* Attendance management */}
        <Route path="/attendance" element={<Attendance />} />
        <Route path="/attendance/student" element={<StudentAttendancePage />} />

        {/* Batch management */}
        <Route element={<DashboardLayout />}>
          <Route path="/batches" element={<MyBatchesPage />} />
        </Route>

        <Route path="*" element={<Navigate to="/students" replace />} />
      </Routes>
    </BrowserRouter>
  );
}
