import { BarChart3, Clock3 } from "lucide-react";
import type {
  AttendanceRecord,
  CourseAttendance,
  MonthlyReport,
} from "../types";
import StatusBadge from "./StatusBadge";

const courseIcons = ["BA", "01", "02", "03", "</>"];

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
  if (!courses.length) return <p className="p-6 text-center text-sm text-[#625c73]">No batch attendance to show.</p>;
  return (
    <div className="overflow-x-auto px-3 pb-3">
      <table className="w-full min-w-[600px] border-collapse text-left text-sm">
        <thead className="bg-[linear-gradient(100deg,#edf5ff_0%,#f5f3ff_58%,#fbfaff_100%)] text-[#625c73]"><tr><th className="border-b border-[#e4e9f7] px-4 py-3">Batch</th><th className="border-b border-[#e4e9f7] px-4 py-3">Classes</th><th className="border-b border-[#e4e9f7] px-4 py-3">Present</th><th className="border-b border-[#e4e9f7] px-4 py-3">Attendance</th></tr></thead>
        <tbody>
          {courses.map((course, index) => (
            <tr key={course.id} className="border-b border-[#eef1f8] text-[#625c73] last:border-b-0">
              <th scope="row" className="px-4 py-3">
                <span className="flex items-center gap-2">
                  <span className="grid h-8 w-8 place-items-center rounded-xl bg-[#edf5ff] text-xs font-bold text-[#0878f9]">{courseIcons[index % courseIcons.length]}</span>
                  <span><b className="text-[#302b42]">{course.name}</b><small className="block text-[#9189a2]">{course.code}</small></span>
                </span>
              </th>
              <td className="px-4 py-3">{course.total_classes}</td>
              <td className="px-4 py-3">{course.present_count}</td>
              <td className="px-4 py-3">
                <span className="flex items-center gap-3">
                  <span className="block h-2.5 w-28 overflow-hidden rounded-full bg-[#edf5ff]" role="progressbar"
                    aria-label={`${course.name} attendance`}
                    aria-valuenow={course.attendance_percentage}
                    aria-valuemin={0} aria-valuemax={100}>
                    <span className="block h-full rounded-full bg-[linear-gradient(105deg,#0878f9,#682be5)]" style={{ width: `${Math.min(course.attendance_percentage, 100)}%` }} />
                  </span>
                  <b className="text-[#302b42]">{course.attendance_percentage}%</b>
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
        <thead><tr><th>Session</th><th>Batch</th><th>Date</th><th>Batch Code</th><th>Status</th></tr></thead>
        <tbody>
          {sessions.map((session) => (
            <tr key={session.id}>
              <th scope="row"><b>{session.session_name}</b></th>
              <td>{session.course_name}</td>
              <td>{formatDate(session.date)}</td>
              <td>{session.course_code}</td>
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
