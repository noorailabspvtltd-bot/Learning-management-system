import { BarChart3, Clock3 } from "lucide-react";
import type {
  AttendanceRecord,
  CourseAttendance,
  MonthlyReport,
} from "../types";
import StatusBadge from "./StatusBadge";

const courseIcons = ["PY", "DB", "AI", "DV", "</>"];

function formatDate(value: string) {
  return new Intl.DateTimeFormat("en", {
    weekday: "short", day: "numeric", month: "short", year: "numeric",
  }).format(new Date(`${value}T00:00:00`));
}

function formatMonth(year: number, month: number) {
  return new Intl.DateTimeFormat("en", { month: "long", year: "numeric" })
    .format(new Date(year, month - 1, 1));
}

export function CourseWise({ courses }: { courses: CourseAttendance[] }) {
  if (!courses.length) return <p className="empty-copy">No course attendance to show.</p>;
  return (
    <div className="table-scroll">
      <table className="attendance-table">
        <thead><tr><th>Course</th><th>Classes</th><th>Present</th><th>Attendance</th></tr></thead>
        <tbody>
          {courses.map((course, index) => (
            <tr key={course.id}>
              <th scope="row">
                <span className="course-name">
                  <span className={`course-icon course-icon-${index % 5}`}>{courseIcons[index % courseIcons.length]}</span>
                  <span><b>{course.name}</b><small>{course.code}</small></span>
                </span>
              </th>
              <td>{course.total_classes}</td>
              <td>{course.present_count}</td>
              <td>
                <span className="progress-cell">
                  <span className="progress-track" role="progressbar"
                    aria-label={`${course.name} attendance`}
                    aria-valuenow={course.attendance_percentage}
                    aria-valuemin={0} aria-valuemax={100}>
                    <span style={{ width: `${Math.min(course.attendance_percentage, 100)}%` }} />
                  </span>
                  <b>{course.attendance_percentage}%</b>
                </span>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function SessionWise({ sessions }: { sessions: AttendanceRecord[] }) {
  if (!sessions.length) return <p className="empty-copy">No session records to show.</p>;
  return (
    <div className="table-scroll">
      <table className="attendance-table session-table">
        <thead><tr><th>Session</th><th>Course</th><th>Date</th><th>Duration</th><th>Status</th></tr></thead>
        <tbody>
          {sessions.map((session) => (
            <tr key={session.id}>
              <th scope="row"><b>{session.session_name}</b></th>
              <td>{session.course_name}</td>
              <td>{formatDate(session.date)}</td>
              <td>{session.duration_minutes} min</td>
              <td><StatusBadge status={session.status} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function MonthlyReportView({ report }: { report: MonthlyReport }) {
  const delta = report.attendance_percentage - report.previous_month.attendance_percentage;
  return (
    <div className="monthly-report">
      <div className="monthly-heading">
        <span className="monthly-icon"><BarChart3 aria-hidden="true" /></span>
        <div><small>Monthly Attendance</small><h3>{formatMonth(report.year, report.month)}</h3></div>
        <strong>{report.attendance_percentage}%</strong>
      </div>
      <div className="monthly-progress"><span style={{ width: `${Math.min(report.attendance_percentage, 100)}%` }} /></div>
      <div className="monthly-stats">
        <span><i className="status-present" />{report.present_count} Present</span>
        <span><i className="status-late" />{report.late_count} Late</span>
        <span><i className="status-absent" />{report.absent_count} Absent</span>
        <span><Clock3 size={15} />{report.total_classes} Classes</span>
      </div>
      <p className="comparison">
        Compared with {formatMonth(report.previous_month.year, report.previous_month.month)}:
        <b className={delta >= 0 ? "positive-change" : "negative-change"}>
          {delta >= 0 ? "+" : ""}{delta.toFixed(1)} percentage points
        </b>
      </p>
    </div>
  );
}
