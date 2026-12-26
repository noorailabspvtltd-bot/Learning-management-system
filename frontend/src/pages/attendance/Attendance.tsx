
import { Download, Users, CheckCircle, XCircle, ChevronDown } from "lucide-react";
import { useEffect, useMemo, useState } from "react";
import AttendanceTable from "../../components/attendance/AttendanceTable";
import { exportAttendance, getAttendanceDashboard, getAttendanceReport, getBatches } from "../../api/attendanceApi";
import type { AttendanceDashboard, AttendanceReportRow, BatchOption } from "../../types/attendance";

export default function Attendance() {
  const monthOptions = useMemo(() => {
    const options: { value: string; label: string }[] = [];
    const now = new Date();
    for (let offset = 0; offset < 12; offset += 1) {
      const date = new Date(now.getFullYear(), now.getMonth() - offset, 1);
      options.push({
        value: `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`,
        label: date.toLocaleDateString("en-US", { month: "short", year: "numeric" }),
      });
    }
    return options;
  }, []);

  const [month, setMonth] = useState(monthOptions[0].value);
  const [batchId, setBatchId] = useState("");
  const [batches, setBatches] = useState<BatchOption[] | null>(null); // null while loading
  const [dashboard, setDashboard] = useState<AttendanceDashboard | null>(null);
  const [students, setStudents] = useState<AttendanceReportRow[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [exporting, setExporting] = useState(false);
  const [exportError, setExportError] = useState("");

  useEffect(() => {
    let cancelled = false;
    getBatches()
      .then((items) => { if (!cancelled) setBatches(items); })
      .catch(() => { if (!cancelled) setError("Could not load batches."); });
    return () => { cancelled = true; };
  }, []);

  useEffect(() => {
    let cancelled = false;
    Promise.all([getAttendanceDashboard(month, batchId), getAttendanceReport(month, batchId)])
      .then(([dashboardData, reportRows]) => {
        if (cancelled) return;
        setDashboard(dashboardData);
        setStudents(reportRows);
      })
      .catch(() => {
        if (!cancelled) setError("Could not load attendance data. Please try again.");
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => { cancelled = true; };
  }, [month, batchId]);

  const averageAttendance = dashboard?.average_attendance ?? 0;

  const handleExport = async () => {
    setExporting(true);
    setExportError("");
    try {
      await exportAttendance(month, batchId);
    } catch {
      setExportError("Could not export attendance. Please try again.");
    } finally {
      setExporting(false);
    }
  };

  if (batches?.length === 0) {
    return (
      <>
        <h1 className="mb-7 text-[34px] font-bold tracking-[-0.045em] text-[#19172c]">Attendance</h1>
        <p role="status" className="rounded-2xl bg-[#f1edfb] p-6 text-sm font-medium text-[#625a7b]">
          No batches assigned to you.
        </p>
      </>
    );
  }

  return (
    <>
      <h1 className="mb-7 text-[34px] font-bold tracking-[-0.045em] text-[#19172c]">
        Attendance
      </h1>

      {/* Filters */}
      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap gap-3">
          <label className="relative">
            <span className="sr-only">Select batch</span>
            <select
              value={batchId}
              onChange={(event) => {
                setLoading(true);
                setError("");
                setBatchId(event.target.value);
              }}
              className="h-11 appearance-none rounded-xl border border-[#e6e0f5] bg-white px-4 pr-10 text-sm font-semibold text-[#35304a]"
            >
              <option value="">All Batches</option>
              {batches?.map((batch) => (
                <option key={batch.id} value={batch.id}>{batch.name}</option>
              ))}
            </select>
            <ChevronDown aria-hidden="true" size={17} className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[#6c6680]" />
          </label>

          <label className="relative">
            <span className="sr-only">Select month</span>
            <select
              value={month}
              onChange={(event) => {
                setLoading(true);
                setError("");
                setMonth(event.target.value);
              }}
              className="h-11 appearance-none rounded-xl border border-[#e6e0f5] bg-white px-4 pr-10 text-sm font-semibold text-[#35304a]"
            >
              {monthOptions.map((option) => (
                <option key={option.value} value={option.value}>{option.label}</option>
              ))}
            </select>
            <ChevronDown aria-hidden="true" size={17} className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-[#6c6680]" />
          </label>
        </div>

        <button
          type="button"
          onClick={() => void handleExport()}
          disabled={exporting}
          className="inline-flex h-11 items-center gap-2 rounded-xl border border-[#e5def8] bg-white px-4 text-sm font-semibold text-purple-700 shadow-sm hover:bg-purple-50 disabled:cursor-wait disabled:opacity-60"
        >
          <Download size={17} />
          {exporting ? "Exporting…" : "Export"}
        </button>
      </div>
      {exportError && <p role="alert" aria-live="polite" className="mb-3 text-sm font-medium text-red-600">{exportError}</p>}

      {/* Summary Cards */}
      <div className="mb-8 grid grid-cols-1 items-center gap-5 sm:grid-cols-2 xl:grid-cols-4">

        {/* Circular Attendance Chart */}
        <div className="flex items-center justify-center">
          {loading ? (
            <div className="h-40 w-40 animate-pulse rounded-full bg-[#f0eafe]" />
          ) : (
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
          )}
        </div>

        {/* Total Students */}
        <div className="flex items-center gap-4 rounded-2xl bg-[#f0eafe] p-6">
          <Users size={30} className="shrink-0 text-purple-600" />
          <div>
            {loading ? <div className="h-9 w-12 animate-pulse rounded bg-[#e4daf7]" /> : <h2 className="text-3xl font-bold text-[#19172c]">{dashboard?.total_students ?? 0}</h2>}
            <p className="text-sm text-[#625a7b]">Total Students</p>
          </div>
        </div>

        {/* Present */}
        <div className="flex items-center gap-4 rounded-2xl bg-green-50 p-6">
          <CheckCircle size={30} className="shrink-0 text-green-600" />
          <div>
            {loading ? <div className="h-9 w-12 animate-pulse rounded bg-green-100" /> : <h2 className="text-3xl font-bold text-green-800">{dashboard?.present_students ?? 0}</h2>}
            <p className="text-sm text-green-700">Present</p>
          </div>
        </div>

        {/* Absent */}
        <div className="flex items-center gap-4 rounded-2xl bg-red-50 p-6">
          <XCircle size={30} className="shrink-0 text-red-600" />
          <div>
            {loading ? <div className="h-9 w-12 animate-pulse rounded bg-red-100" /> : <h2 className="text-3xl font-bold text-red-800">{dashboard?.absent_students ?? 0}</h2>}
            <p className="text-sm text-red-700">Absent</p>
          </div>
        </div>
      </div>

      {/* Student Attendance Table */}
      {dashboard?.trend !== null && dashboard?.trend !== undefined && (
        <p className={`mb-3 text-sm font-semibold ${dashboard.trend >= 0 ? "text-green-700" : "text-red-700"}`}>
          {dashboard.trend >= 0 ? "↑ +" : "↓ "}
          {dashboard.trend >= 0 ? dashboard.trend : Math.abs(dashboard.trend)}% compared to previous month
        </p>
      )}
      <AttendanceTable students={students} loading={loading} error={error} />
    </>
  );
}
                          