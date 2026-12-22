import type { RouteObject } from "react-router-dom";
import RequireRole from "../auth/RequireRole";
import StudentLayout from "../layouts/StudentLayout";
import CourseManagement from "../modules/course-management/CourseManagement";
import StudentAssignments from "../pages/assignments/StudentAssignments";
import StudentAttendancePage from "../pages/attendance/student/AttendancePage";
import StudentDashboard from "../pages/dashboards/StudentDashboard";

export const studentRoutes: RouteObject = {
  path: "/student",
  element: <RequireRole roles={["STUDENT"]}><StudentLayout /></RequireRole>,
  children: [
    { index: true, element: <StudentDashboard /> },
    { path: "courses", element: <CourseManagement /> },
    { path: "assignments", element: <StudentAssignments /> },
    { path: "attendance", element: <StudentAttendancePage /> },
  ],
};
