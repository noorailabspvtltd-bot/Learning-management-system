import type { AttendanceReportStudent } from "../../types/attendance";

interface AttendanceTableProps {
  students: AttendanceReportStudent[];
  loading: boolean;
}

export default function AttendanceTable({ students, loading }: AttendanceTableProps) {
  return (
    <div className="overflow-x-auto rounded-2xl bg-[#f1edfb] p-3">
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
          {!loading && students.length === 0 && (
            <tr className="bg-white text-sm text-[#4c485e] shadow-sm">
              <td colSpan={5} className="rounded-xl px-4 py-8 text-center">
                Attendance records not available for selected month.
              </td>
            </tr>
          )}
          {students.map((student) => (
            <tr
              key={student.id}
              className="bg-white text-sm text-[#4c485e] shadow-sm"
            >
              <td className="rounded-l-xl px-4 py-4">{student.id}</td>
              <td className="px-4 py-4 font-semibold text-[#211e31]">
                {student.name}
              </td>
              <td className="px-4 py-4">{student.classes}</td>
              <td className="px-4 py-4">{student.present}</td>
              <td className="rounded-r-xl px-4 py-4">
                <div className="flex items-center gap-3">
                  <div className="h-2.5 w-32 rounded-full bg-[#e9e3f8]">
                    <div
                      className={`h-2.5 rounded-full ${
                        student.classes > 0 && student.attendance_percentage < 75
                          ? "bg-red-500"
                          : "bg-purple-600"
                      }`}
                      style={{ width: `${student.attendance_percentage}%` }}
                    />
                  </div>
                  <span className="font-semibold text-[#211e31]">
                    {student.attendance_percentage}%
                  </span>
                  {student.classes > 0 && student.attendance_percentage === 100 && (
                    <span className="rounded-full bg-green-100 px-2 py-1 text-xs font-semibold text-green-700">
                      Perfect
                    </span>
                  )}
                  {student.classes > 0 && student.attendance_percentage < 75 && (
                    <span className="rounded-full bg-red-100 px-2 py-1 text-xs font-semibold text-red-700">
                      Low
                    </span>
                  )}
                </div>
              </td>
            </tr>
          ))}
          {loading && (
            <>
              {[1, 2, 3, 4].map((row) => (
                <tr key={row} className="bg-white shadow-sm" role="status" aria-label="Loading attendance">
                  <td className="rounded-l-xl px-4 py-4">
                    <div className="h-4 w-6 animate-pulse rounded bg-[#e9e3f8]" />
                  </td>
                  <td className="px-4 py-4">
                    <div className="h-4 w-36 animate-pulse rounded bg-[#e9e3f8]" />
                  </td>
                  <td className="px-4 py-4">
                    <div className="h-4 w-10 animate-pulse rounded bg-[#e9e3f8]" />
                  </td>
                  <td className="px-4 py-4">
                    <div className="h-4 w-10 animate-pulse rounded bg-[#e9e3f8]" />
                  </td>
                  <td className="rounded-r-xl px-4 py-4">
                    <div className="h-2.5 w-32 animate-pulse rounded-full bg-[#e9e3f8]" />
                  </td>
                </tr>
              ))}
            </>
          )}
        </tbody>
      </table>
    </div>
  );
}
