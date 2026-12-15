import { BrowserRouter, Routes, Route, Navigate } from "react-router-dom";
import StudentList from "./pages/students/StudentList";
import StudentForm from "./pages/students/StudentForm";
import StudentDetails from "./pages/students/StudentDetails";
import AssignmentList from "./pages/assignments/AssignmentList";
import AssignmentForm from "./pages/assignments/AssignmentForm";
import AssignmentSubmissions from "./pages/assignments/AssignmentSubmissions";
import StudentAssignments from "./pages/assignments/StudentAssignments";
import AssessmentList from "./pages/assessments/AssessmentList";

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Navigate to="/students" />} />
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
        <Route path="*" element={<Navigate to="/students" replace />} />
      </Routes>
    </BrowserRouter>
  );
}