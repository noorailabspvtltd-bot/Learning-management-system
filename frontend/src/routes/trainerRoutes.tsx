import type { RouteObject } from "react-router-dom";
import RequireRole from "../auth/RequireRole";
import TrainerLayout from "../layouts/TrainerLayout";
import CourseManagement from "../modules/course-management/CourseManagement";
import AssessmentList from "../pages/assessments/AssessmentList";
import AssignmentForm from "../pages/assignments/AssignmentForm";
import AssignmentList from "../pages/assignments/AssignmentList";
import AssignmentSubmissions from "../pages/assignments/AssignmentSubmissions";
import Attendance from "../pages/attendance/Attendance";
import TrainerDashboard from "../pages/dashboards/TrainerDashboard";
import { MyBatchesPage } from "../pages/MyBatchesPage";

export const trainerRoutes: RouteObject = {
  path: "/trainer",
  element: <RequireRole roles={["TRAINER"]}><TrainerLayout /></RequireRole>,
  children: [
    { index: true, element: <TrainerDashboard /> },
    // The batches page styles are scoped under .dashboard-shell (from DashboardLayout).
    { path: "batches", element: <div className="dashboard-shell"><MyBatchesPage readOnly /></div> },
    { path: "attendance", element: <Attendance /> },
    { path: "assignments", element: <AssignmentList /> },
    { path: "assignments/new", element: <AssignmentForm /> },
    { path: "assignments/:id/edit", element: <AssignmentForm /> },
    { path: "assignments/:id/submissions", element: <AssignmentSubmissions /> },
    { path: "assessments", element: <AssessmentList /> },
    { path: "courses", element: <CourseManagement /> },
  ],
};
