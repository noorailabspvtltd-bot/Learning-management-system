import {
  BarChart3,
  BookOpen,
  CalendarDays,
  CheckSquare,
  ClipboardList,
  GraduationCap,
  LayoutDashboard,
  UserCog,
  Users,
  type LucideIcon,
} from "lucide-react";

export type MenuItem = {
  label: string;
  path: string;
  icon: LucideIcon;
  /** Match the path exactly (used for each portal's Dashboard). */
  end?: boolean;
};

export const adminMenu: MenuItem[] = [
  { label: "Dashboard", path: "/admin", icon: LayoutDashboard, end: true },
  { label: "Students", path: "/admin/students", icon: Users },
  { label: "Trainers", path: "/admin/trainers", icon: UserCog },
  { label: "Batches", path: "/admin/batches", icon: BookOpen },
  { label: "Courses", path: "/admin/courses", icon: GraduationCap },
];

export const trainerMenu: MenuItem[] = [
  { label: "Dashboard", path: "/trainer", icon: LayoutDashboard, end: true },
  { label: "My Batches", path: "/trainer/batches", icon: BookOpen },
  { label: "Attendance", path: "/trainer/attendance", icon: CheckSquare },
  { label: "Assignments", path: "/trainer/assignments", icon: ClipboardList },
  { label: "Assessments", path: "/trainer/assessments", icon: BarChart3 },
  { label: "Courses", path: "/trainer/courses", icon: GraduationCap },
];

export const studentMenu: MenuItem[] = [
  { label: "Dashboard", path: "/student", icon: LayoutDashboard, end: true },
  { label: "My Courses", path: "/student/courses", icon: GraduationCap },
  { label: "My Assignments", path: "/student/assignments", icon: ClipboardList },
  { label: "My Attendance", path: "/student/attendance", icon: CalendarDays },
];
