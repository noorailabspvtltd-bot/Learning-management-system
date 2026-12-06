
import type { AttendanceReportRow } from "../../types/attendance";

interface AttendanceTableProps {
  students: AttendanceReportRow[];
  loading: boolean;
  error: string;
}

export default function AttendanceTable({ students, loading, error }: AttendanceTableProps) {
  return (
    <div className="overflow-x-auto rounded-2xl bg-[#f1edfb] p-3">
      {loading && (
        <div className="space-y-2" aria-label="Loading attendance">
          {[1, 2, 3, 4].map((item) => (
            <div key={item} className="h-12 animate-pulse rounded-xl bg-white/70" />
          ))}
        </div>
      )}
      {error && <p role="alert" aria-live="polite" className="p-6 text-sm font-medium text-red-600">{error}</p>}
      {!loading && !error && students.length === 0 && (
        <p role="status" aria-live="polite" className="p-6 text-sm font-medium text-[#625a7b]">
          Attendance records not available for selected month.
        </p>
      )}
      {!loading && !error && students.length > 0 && (
      <table className="w-full min-w-[700px] border-separate border-spacing-y-2 text-left">
        <thead className="text-sm font-semibold text-[#51496b]">
          <tr>
            <th className="rounded-l-xl bg-[#e9e3f8] px-4 py-4">#</th>
            <th className="bg-[#e9e3f8] px-4 py-4">Student Name</th>
            <th className="bg-[#e9e3f8] px-4 py-4">Classes</th>
            <th className="bg-[#e9e3f8] px-4 py-4">Present</th>
            <th className="rounded-r-xl bg-[#e9e3f8] px-4 py-4">
              Attendance
            </th>
          </tr>
        </thead>

        <tbody>
          {students.map((student, index) => {
            const percentage = student.percentage;
            return (
              <tr
                key={student.id}
                className="bg-white text-sm text-[#4c485e] shadow-sm"
              >
                <td className="rounded-l-xl px-4 py-4">{index + 1}</td>

                <td className="px-4 py-4 font-semibold text-[#211e31]">
                  {student.name}
                </td>

                <td className="px-4 py-4">{student.classes}</td>

                <td className="px-4 py-4">{student.present}</td>

                <td className="rounded-r-xl px-4 py-4">
                  <div className="flex items-center gap-3">
                    <div className="h-2.5 w-32 rounded-full bg-[#e9e3f8]">
                      <div
                        className="h-2.5 rounded-full bg-purple-600"
                        style={{ width: `${percentage}%` }}
                      />
                    </div>

                    <div className="flex items-center gap-2">
                      <span className="font-semibold text-[#211e31]">{percentage}%</span>
                      {percentage < 75 && (
                        <span className="rounded-full bg-red-100 px-2 py-0.5 text-xs font-semibold text-red-700">Low</span>
                      )}
                      {percentage === 100 && (
                        <span className="rounded-full bg-green-100 px-2 py-0.5 text-xs font-semibold text-green-700">Perfect</span>
                      )}
                      {student.trend !== null && (
                        <span className={student.trend >= 0 ? "text-xs font-semibold text-green-700" : "text-xs font-semibold text-red-700"}>
                          {student.trend >= 0 ? "↑ +" : "↓ "}
                          {student.trend >= 0 ? student.trend : Math.abs(student.trend)}%
                        </span>
                      )}
                    </div>
                  </div>
                </td>
              </tr>
            );
          })}
        </tbody>
      </table>
      )}
    </div>
  );
}


