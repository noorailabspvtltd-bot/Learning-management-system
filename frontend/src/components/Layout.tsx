import type { ReactNode } from "react";
import { NavLink } from "react-router-dom";
import {
  LayoutDashboard,
  BookOpen,
  GraduationCap,
  Video,
  Users,
  ClipboardList,
  BarChart3,
  CheckSquare,
  CalendarDays,
  PieChart,
  Folder,
  Megaphone,
  Search,
  Bell,
  ChevronDown,
} from "lucide-react";

const navItems = [
  { label: "Dashboard", path: "/dashboard", icon: LayoutDashboard },
  { label: "My Batches", path: "/batches", icon: BookOpen },
  { label: "Courses", path: "/courses", icon: GraduationCap },
  { label: "Live Classes", path: "/live-classes", icon: Video },
  { label: "Students", path: "/students", icon: Users },
  { label: "Assignments", path: "/trainer/assignments", icon: ClipboardList },
  { label: "Assessments", path: "/assessments", icon: BarChart3 },
  { label: "Attendance", path: "/attendance", icon: CheckSquare },
  { label: "Reports", path: "/reports", icon: PieChart },
  { label: "Resources", path: "/resources", icon: Folder },
  { label: "Announcements", path: "/announcements", icon: Megaphone },
];

interface LayoutProps {
  children: ReactNode;
  role?: "trainer" | "student";
}

export default function Layout({ children, role = "trainer" }: LayoutProps) {
  const visibleNavItems =
    role === "student"
      ? [
          { label: "My Assignments", path: "/student/assignments", icon: ClipboardList },
          { label: "My Attendance", path: "/attendance/student", icon: CalendarDays },
        ]
      : navItems;

  return (
    <div className="flex min-h-screen bg-[#f8faff] text-[#1d2037]">
      <aside className="sticky top-0 hidden h-screen w-[300px] shrink-0 overflow-y-auto border-r border-[#efebf5] bg-white px-4 py-5 md:block">
        <div className="mb-8 flex items-center gap-3 px-2">
          <img
            src="/noor-ai-mark.png"
            alt="Noor AI Labs logo"
            className="h-12 w-12 rounded-xl border border-[#e9edff] bg-white object-cover shadow-[0_3px_12px_rgba(58,77,168,0.12)]"
          />
          <div>
            <p className="text-[17px] font-bold leading-tight tracking-[-0.02em] text-[#171525]">Noor AI Labs</p>
            <p className="mt-0.5 text-[13px] font-medium text-[#77728a]">
              LMS - {role === "student" ? "Student" : "Trainer"}
            </p>
          </div>
        </div>
        <nav className="space-y-1.5">
          {visibleNavItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === "/attendance"}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-3 py-2.5 text-[15px] font-medium transition-colors ${
                    isActive
                      ? "bg-[linear-gradient(100deg,#e8f3ff_0%,#f1edff_100%)] text-[#4434a6] font-semibold shadow-[inset_3px_0_0_#1473f9]"
                      : "text-[#596174] hover:bg-[#f5f8ff] hover:text-[#29253c]"
                  }`
                }
              >
                <Icon size={20} strokeWidth={1.9} />
                {item.label}
              </NavLink>
            );
          })}
        </nav>
      </aside>

      <div className="flex-1 flex flex-col">
        <header className="flex flex-col gap-3 border-b border-[#efebf5] bg-white px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-8 sm:py-4">
          <div className="relative w-full max-w-[700px] sm:flex-1">
            <Search
              size={19}
              className="absolute left-4 top-1/2 -translate-y-1/2 text-[#79738d]"
            />
            <input
              className="h-12 w-full rounded-xl border border-[#e3e9f7] bg-[#fbfcff] pl-11 pr-4 text-[14px] text-[#302c40] shadow-[0_2px_10px_rgba(57,83,145,0.05)] outline-none transition placeholder:text-[#89839a] focus:border-[#7097f5] focus:ring-4 focus:ring-[#eaf1ff]"
              placeholder="Search students, batches, assignments..."
            />
          </div>
          <div className="ml-0 flex items-center gap-5 self-end sm:ml-6 sm:self-auto">
            <button aria-label="Notifications" className="relative grid h-10 w-10 place-items-center rounded-full text-[#57536b] transition hover:bg-[#f8f5fd]">
              <Bell size={22} strokeWidth={1.9} />
              <span className="absolute right-2 top-1.5 h-2.5 w-2.5 rounded-full border-2 border-white bg-rose-500" />
            </button>
            <button className="flex items-center gap-2.5 rounded-xl py-1 pl-1 pr-1 text-left transition hover:bg-[#f7f8ff]">
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-[#eeeaff] text-[15px] font-bold text-[#5424cc] ring-2 ring-[#f4f2ff]">
                T
              </div>
              <span className="text-[15px] font-semibold text-[#252238]">
                {role === "student" ? "Student" : "Trainer"}
              </span>
              <ChevronDown size={16} className="text-[#716b83]" />
            </button>
          </div>
        </header>
        <main className="flex-1 p-8">{children}</main>
      </div>
    </div>
  );
}
