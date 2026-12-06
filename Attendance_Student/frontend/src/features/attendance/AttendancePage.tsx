import { useState, type FormEvent } from "react";
import {
  Activity, ArrowUpRight, Award, Bell, BookOpen, CalendarDays, ChartNoAxesColumn,
  Check, ChevronDown, CircleHelp, ClipboardList, Clock3, Code2, Download,
  Folder, House, Layers, Menu, Search, Sparkles, Video, X,
} from "lucide-react";
import { ApiError, attendanceApi } from "./api";
import { CourseWise, MonthlyReportView, SessionWise } from "./components/AttendanceSections";
import CalendarCard from "./components/CalendarCard";
import RecentSessions from "./components/RecentSessions";
import { useAttendanceDashboard, type AttendanceTab } from "./useAttendanceDashboard";

const navigation = [
  { label: "Dashboard", Icon: House },
  { label: "My Courses", Icon: BookOpen },
  { label: "Live Classes", Icon: Video },
  { label: "Assignments", Icon: ClipboardList },
  { label: "Practice Lab", Icon: Code2 },
  { label: "Assessments", Icon: ChartNoAxesColumn },
  { label: "Certificates", Icon: Award },
  { label: "Resources", Icon: Folder },
  { label: "AI Mentor", Icon: Sparkles },
];

function LoadingDashboard() {
  return (
    <div className="dashboard-grid" aria-label="Loading attendance" aria-busy="true">
      <div className="primary-column">
        <div className="skeleton overview-skeleton" />
        <div className="skeleton tabs-skeleton" />
        <div className="skeleton table-skeleton" />
      </div>
      <div className="secondary-column">
        <div className="skeleton calendar-skeleton" />
        <div className="skeleton recent-skeleton" />
      </div>
    </div>
  );
}

function LoginForm({ onSuccess }: { onSuccess: () => void }) {
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  const submit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setSubmitting(true);
    setError("");
    try {
      await attendanceApi.login(username, password);
      onSuccess();
    } catch (caught) {
      setError(caught instanceof Error ? caught.message : "Unable to sign in.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <form className="login-card" onSubmit={submit}>
      <h2>Sign in to view attendance</h2>
      <p>Use your LMS student account.</p>
      <label>Username<input autoComplete="username" required value={username}
        onChange={(event) => setUsername(event.target.value)} /></label>
      <label>Password<input type="password" autoComplete="current-password" required value={password}
        onChange={(event) => setPassword(event.target.value)} /></label>
      {error && <p className="inline-error" role="alert">{error}</p>}
      <button className="primary-button" disabled={submitting}>
        {submitting ? "Signing in…" : "Sign in"}
      </button>
    </form>
  );
}

function AttendancePage() {
  const [activeTab, setActiveTab] = useState<AttendanceTab>("course");
  const [monthDate, setMonthDate] = useState(() => {
    const now = new Date();
    return { year: now.getFullYear(), month: now.getMonth() + 1 };
  });
  const [menuOpen, setMenuOpen] = useState(false);
  const [exportOpen, setExportOpen] = useState(false);
  const [exportError, setExportError] = useState("");
  const [failedExport, setFailedExport] = useState<"csv" | "xlsx" | "pdf" | null>(null);
  const { data, loading, error, retry } = useAttendanceDashboard(
    monthDate.year, monthDate.month, activeTab,
  );

  const setMonth = (year: number, month: number) => setMonthDate({ year, month });
  const exportReport = async (format: "csv" | "xlsx" | "pdf") => {
    setExportError("");
    setFailedExport(null);
    try {
      await attendanceApi.export(format, monthDate.year, monthDate.month);
    } catch {
      setExportError("The attendance report could not be exported.");
      setFailedExport(format);
    }
  };

  return (
    <div className="app-shell">
      <aside className={`sidebar ${menuOpen ? "sidebar-open" : ""}`}>
        <div className="brand">
          <span className="brand-mark"><Layers aria-hidden="true" /></span>
          <span><b>Noor AI Labs</b><small>LMS</small></span>
          <button className="icon-button close-menu" aria-label="Close navigation" onClick={() => setMenuOpen(false)}><X /></button>
        </div>
        <nav className="side-nav" aria-label="Main navigation">
          {navigation.map(({ label, Icon }) => (
            <a href="#" className="nav-link" key={label} onClick={(event) => event.preventDefault()}>
              <Icon aria-hidden="true" />{label}
            </a>
          ))}
          <div className="nav-divider" />
          <a href="#" className="nav-link" onClick={(event) => event.preventDefault()}><CircleHelp />Help &amp; Support</a>
          <a href="#" className="nav-link" onClick={(event) => event.preventDefault()}><Bell />Notifications</a>
          <a href="#" className="nav-link" onClick={(event) => event.preventDefault()}><CalendarDays />Schedule / Calendar</a>
          <a href="#attendance" className="nav-link nav-link-active" aria-current="page">
            <CalendarDays aria-hidden="true" />Attendance
          </a>
        </nav>
      </aside>

      <div className="content-shell">
        <header className="topbar">
          <button className="icon-button menu-button" aria-label="Open navigation" onClick={() => setMenuOpen(true)}><Menu /></button>
          <label className="search-box">
            <Search aria-hidden="true" size={19} />
            <input aria-label="Search courses, classes, assignments" placeholder="Search courses, classes, assignments..." />
          </label>
          <div className="topbar-actions">
            <button className="icon-button notification-button" aria-label="Notifications"><Bell /><i /></button>
            <span className="topbar-divider" />
            <button className="profile-button">
              <span className="avatar">{data?.student.name.slice(0, 1).toUpperCase() ?? "S"}</span>
              <b>{data?.student.name ?? "Student"}</b><ChevronDown size={16} />
            </button>
          </div>
        </header>

        <main className="page-content" id="attendance">
          <div className="page-heading">
            <div className="heading-title">
              <CalendarDays aria-hidden="true" />
              <div><h1>Attendance</h1><p>Track your class attendance and participation.</p></div>
            </div>
            {data && (
              <div className="export-menu">
                <button className="secondary-button" aria-haspopup="menu" aria-expanded={exportOpen}
                  onClick={() => setExportOpen((open) => !open)}>
                  <Download size={16} /> Export <ChevronDown size={15} />
                </button>
                <div className={`export-options ${exportOpen ? "export-options-open" : ""}`} role="menu">
                  {(["csv", "xlsx", "pdf"] as const).map((format) => (
                    <button key={format} role="menuitem" onClick={() => {
                      setExportOpen(false);
                      void exportReport(format);
                    }}>
                      <Download size={15} />
                      {format.toUpperCase()}
                    </button>
                  ))}
                </div>
              </div>
            )}
          </div>
          {exportError && (
            <div className="export-error" role="alert">
              {exportError}
              {failedExport && <button className="text-button" onClick={() => void exportReport(failedExport)}>Retry</button>}
            </div>
          )}

          {loading && !data ? <LoadingDashboard /> : null}
          {error && (
            <section className="error-card" role="alert">
              <div><strong>Attendance data couldn’t be loaded.</strong><p>{error.message}</p></div>
              <button className="secondary-button" onClick={retry}>Retry <ArrowUpRight size={16} /></button>
              {(error instanceof ApiError && (error.status === 401 || error.status === 403)) && (
                <LoginForm onSuccess={retry} />
              )}
            </section>
          )}

          {data && (
            <div className="dashboard-grid">
              <div className="primary-column">
                <section className="overview-grid" aria-label="Attendance overview">
                  <article className="overview-card panel">
                    <div className="attendance-ring" style={{
                      background: `conic-gradient(#5422e8 ${Math.min(data.summary.attendance_percentage, 100) * 3.6}deg, #eee9ff 0deg)`,
                    }}>
                      <span>{data.summary.attendance_percentage}%</span>
                    </div>
                    <div className="overview-copy">
                      <h2>Overall Attendance</h2>
                      <p><b>{data.summary.classes_attended}</b> / {data.summary.total_classes} Classes</p>
                      <span className={`attendance-quality ${data.summary.attendance_percentage >= 75 ? "quality-good" : "quality-low"}`}>
                        <Check size={15} />{data.summary.attendance_percentage >= 75 ? "Good Attendance" : "Needs Improvement"}
                      </span>
                    </div>
                  </article>
                  <div className="stats-grid">
                    <StatCard label="Total Classes" count={data.summary.total_classes} className="stat-total" Icon={CalendarDays} />
                    <StatCard label="Present" count={data.summary.present_count} className="stat-present" Icon={Check} />
                    <StatCard label="Late" count={data.summary.late_count} className="stat-late" Icon={Clock3} />
                    <StatCard label="Absent" count={data.summary.absent_count} className="stat-absent" Icon={Activity} />
                  </div>
                </section>

                <div className="tab-toolbar">
                  <div className="tab-list" role="tablist" aria-label="Attendance views">
                    {([
                      ["course", "Course-wise"],
                      ["session", "Session-wise"],
                      ["monthly", "Monthly Report"],
                    ] as const).map(([tab, label]) => (
                      <button key={tab} role="tab" aria-selected={activeTab === tab}
                        className={activeTab === tab ? "tab-button tab-active" : "tab-button"}
                        onClick={() => setActiveTab(tab)}>{label}</button>
                    ))}
                  </div>
                </div>

                <section className="panel data-panel">
                  <h2 className="section-title">
                    {activeTab === "course" && "Course-wise Attendance"}
                    {activeTab === "session" && "Session-wise Attendance"}
                    {activeTab === "monthly" && "Monthly Attendance Report"}
                  </h2>
                  {activeTab === "course" && <CourseWise courses={data.courses} />}
                  {activeTab === "session" && <SessionWise sessions={data.sessions ?? []} />}
                  {activeTab === "monthly" && data.monthly && <MonthlyReportView report={data.monthly} />}
                </section>
              </div>

              <div className="secondary-column">
                <CalendarCard calendar={data.calendar} onMonthChange={setMonth} />
                <RecentSessions sessions={data.recent} onViewAll={() => setActiveTab("session")} />
              </div>
            </div>
          )}
        </main>
      </div>
    </div>
  );
}

function StatCard({
  label,
  count,
  className,
  Icon,
}: {
  label: string;
  count: number;
  className: string;
  Icon: typeof CalendarDays;
}) {
  return (
    <article className={`stat-card ${className}`}>
      <Icon aria-hidden="true" />
      <div><strong>{count}</strong><span>{label}</span></div>
    </article>
  );
}

export default AttendancePage;
