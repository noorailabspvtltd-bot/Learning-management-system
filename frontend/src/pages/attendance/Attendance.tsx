
import { Download, Users, CheckCircle, XCircle } from "lucide-react";
import Layout from "../../components/Layout";
import AttendanceTable from "../../components/attendance/AttendanceTable";

export default function Attendance() {
  const averageAttendance = 92;

  return (
    <Layout>
      <h1 className="mb-7 text-[34px] font-bold tracking-[-0.045em] text-[#19172c]">
        Attendance
      </h1>

      {/* Filters */}
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap gap-3">
          <select className="h-11 rounded-xl border border-[#e6e0f5] bg-white px-4 text-sm font-semibold text-[#35304a]">
            <option>Batch A</option>
            <option>Batch B</option>
          </select>

          <select className="h-11 rounded-xl border border-[#e6e0f5] bg-white px-4 text-sm font-semibold text-[#35304a]">
            <option>Nov 2026</option>
            <option>Oct 2026</option>
          </select>
        </div>

        <button
          type="button"
          className="inline-flex h-11 items-center gap-2 rounded-xl border border-[#e5def8] bg-white px-4 text-sm font-semibold text-purple-700 shadow-sm hover:bg-purple-50"
        >
          <Download size={17} />
          Export
        </button>
      </div>

      {/* Summary Cards */}
      <div className="mb-8 grid grid-cols-1 items-center gap-5 sm:grid-cols-2 xl:grid-cols-4">

        {/* Circular Attendance Chart */}
        <div className="flex items-center justify-center">
          <div
            className="flex h-40 w-40 items-center justify-center rounded-full"
            style={{
              background: `conic-gradient(#6818e8 0% ${averageAttendance}%, #e9ddff ${averageAttendance}% 100%)`,
            }}
            role="img"
            aria-label={`${averageAttendance}% average attendance`}
          >
            <div className="flex h-32 w-32 flex-col items-center justify-center rounded-full bg-white">
              <h2 className="text-4xl font-bold text-[#19172c]">
                {averageAttendance}%
              </h2>
              <p className="text-sm font-semibold text-[#625a7b]">
                Average
              </p>
            </div>
          </div>
        </div>

        {/* Total Students */}
        <div className="flex items-center gap-4 rounded-2xl bg-[#f0eafe] p-6">
          <Users size={30} className="shrink-0 text-purple-600" />
          <div>
            <h2 className="text-3xl font-bold text-[#19172c]">32</h2>
            <p className="text-sm text-[#625a7b]">Total Students</p>
          </div>
        </div>

        {/* Present */}
        <div className="flex items-center gap-4 rounded-2xl bg-green-50 p-6">
          <CheckCircle size={30} className="shrink-0 text-green-600" />
          <div>
            <h2 className="text-3xl font-bold text-green-800">29</h2>
            <p className="text-sm text-green-700">Present</p>
          </div>
        </div>

        {/* Absent */}
        <div className="flex items-center gap-4 rounded-2xl bg-red-50 p-6">
          <XCircle size={30} className="shrink-0 text-red-600" />
          <div>
            <h2 className="text-3xl font-bold text-red-800">2</h2>
            <p className="text-sm text-red-700">Absent</p>
          </div>
        </div>
      </div>

      {/* Student Attendance Table */}
      <AttendanceTable />
    </Layout>
  );
}
                          