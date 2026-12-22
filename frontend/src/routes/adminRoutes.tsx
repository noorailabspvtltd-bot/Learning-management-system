import type { RouteObject } from "react-router-dom";
import RequireRole from "../auth/RequireRole";
import AdminLayout from "../layouts/AdminLayout";
import CourseManagement from "../modules/course-management/CourseManagement";
import AdminDashboard from "../pages/dashboards/AdminDashboard";
import { MyBatchesPage } from "../pages/MyBatchesPage";
import StudentDetails from "../pages/students/StudentDetails";
import StudentForm from "../pages/students/StudentForm";
import StudentList from "../pages/students/StudentList";
import TrainersPlaceholder from "../pages/trainers/TrainersPlaceholder";

export const adminRoutes: RouteObject = {
  path: "/admin",
  element: <RequireRole roles={["ADMIN"]}><AdminLayout /></RequireRole>,
  children: [
    { index: true, element: <AdminDashboard /> },
    { path: "students", element: <StudentList /> },
    { path: "students/new", element: <StudentForm /> },
    { path: "students/:id", element: <StudentDetails /> },
    { path: "students/:id/edit", element: <StudentForm /> },
    { path: "trainers", element: <TrainersPlaceholder /> },
    // The batches page styles are scoped under .dashboard-shell (from DashboardLayout).
    { path: "batches", element: <div className="dashboard-shell"><MyBatchesPage /></div> },
    { path: "courses", element: <CourseManagement /> },
  ],
};
