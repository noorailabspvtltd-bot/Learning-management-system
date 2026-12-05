import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Download, Users, CheckCircle, XCircle } from "lucide-react";
import type { AttendanceSummary } from "../../types/attendance";
import { getApiErrorMessage } from "../../services/api";
import {
  downloadAttendanceExport,
  getAttendanceSummary,
} from "../../services/attendance";
import Layout from "../../components/Layout";
import AttendanceTable from "../../components/attendance/AttendanceTable";

const now = new Date();

function monthOptions() {
  return Array.from({ length: 12 }, (_, index) => {
    const date = new Date(now.getFullYear(), now.getMonth() - index, 1);
    return {
      month: date.getMonth() + 1,
      year: date.getFullYear(),
      label: date.toLocaleDateString(undefined, { month: "short", year: "numeric" }),
    };
  });
}

export default function Attendance() {
  const [selectedMonth, setSelectedMonth] = useState(now.getMonth() + 1);
  const [selectedYear, setSelectedYear] = useState(now.getFullYear());
  const [summary, setSummary] = useState<AttendanceSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [exporting, setExporting] = useState(false);
  const [retryKey, setRetryKey] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    getAttendanceSummary({
      month: selectedMonth,
      year: selectedYear,
      signal: controller.signal,
    })
      .then(setSummary)
      .catch((loadError: unknown) => {
        if (!controller.signal.aborted) {
          setSummary(null);
          setError(getApiErrorMessage(loadError));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [selectedMonth, selectedYear, retryKey]);

  async function exportReport() {
    setExporting(true);
    setError("");
    try {
      const blob = await downloadAttendanceExport({
        month: selectedMonth,
        year: selectedYear,
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `attendance-${selectedYear}-${String(selectedMonth).padStart(2, "0")}.xlsx`;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (exportError: unknown) {
      setError(getApiErrorMessage(exportError));
    } finally {
      setExporting(false);
    }
  }

  const averageAttendance = summary?.average_attendance ?? 0;

  return (
    <Layout>
      <div className="mb-7 flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-[34px] font-bold tracking-[-0.045em] text-[#19172c]">
          Attendance
        </h1>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/attendance/mark"
            className="inline-flex h-11 items-center rounded-xl bg-purple-600 px-4 text-sm font-semibold text-white shadow-sm hover:bg-purple-700"
          >
            Mark Attendance
          </Link>
          <Link
            to="/attendance/history"
            className="inline-flex h-11 items-center rounded-xl border border-[#e5def8] bg-white px-4 text-sm font-semibold text-purple-700 shadow-sm hover:bg-purple-50"
          >
            History
          </Link>
        </div>
      </div>

      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <select
          aria-label="Month"
          value={`${selectedYear}-${selectedMonth}`}
          onChange={(event) => {
            const [year, month] = event.target.value.split("-").map(Number);
            setLoading(true);
            setError("");
            setSelectedYear(year);
            setSelectedMonth(month);
          }}
          className="h-11 rounded-xl border border-[#e6e0f5] bg-white px-4 text-sm font-semibold text-[#35304a]"
        >
          {monthOptions().map((option) => (
            <option
              key={`${option.year}-${option.month}`}
              value={`${option.year}-${option.month}`}
            >
              {option.label}
            </option>
          ))}
        </select>

        <button
          type="button"
          onClick={exportReport}
          disabled={loading || exporting}
          className="inline-flex h-11 items-center gap-2 rounded-xl border border-[#e5def8] bg-white px-4 text-sm font-semibold text-purple-700 shadow-sm hover:bg-purple-50 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <Download size={17} />
          {exporting ? "Exporting…" : "Export"}
        </button>
      </div>

      {error && (
        <div className="mb-5 flex items-center justify-between gap-4 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">
          <span>{error}</span>
          <button
            type="button"
            onClick={() => {
              setLoading(true);
              setRetryKey((value) => value + 1);
            }}
            className="font-semibold underline"
          >
            Retry
          </button>
        </div>
      )}

      {!loading && !error && summary?.students.length === 0 && (
        <p className="mb-5 rounded-xl bg-white px-4 py-6 text-sm text-[#625a7b]">
          No attendance records found for the selected month.
        </p>
      )}

      <div className="mb-8 grid grid-cols-1 items-center gap-5 sm:grid-cols-2 xl:grid-cols-4">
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
              {loading ? (
                <div className="h-10 w-16 animate-pulse rounded-lg bg-[#e9e3f8]" />
              ) : (
                <h2 className="text-4xl font-bold text-[#19172c]">{averageAttendance}%</h2>
              )}
              <p className="text-sm font-semibold text-[#625a7b]">Average</p>
            </div>
          </div>
        </div>

        <div className="flex items-center gap-4 rounded-2xl bg-[#f0eafe] p-6">
          <Users size={30} className="shrink-0 text-purple-600" />
          <div>
            {loading ? <div className="h-8 w-12 animate-pulse rounded-lg bg-[#ddd3ef]" /> : (
              <h2 className="text-3xl font-bold text-[#19172c]">{summary?.total_students ?? 0}</h2>
            )}
            <p className="text-sm text-[#625a7b]">Total Students</p>
          </div>
        </div>

        <div className="flex items-center gap-4 rounded-2xl bg-green-50 p-6">
          <CheckCircle size={30} className="shrink-0 text-green-600" />
          <div>
            {loading ? <div className="h-8 w-12 animate-pulse rounded-lg bg-green-100" /> : (
              <h2 className="text-3xl font-bold text-green-800">{summary?.present_students ?? 0}</h2>
            )}
            <p className="text-sm text-green-700">Present</p>
          </div>
        </div>

        <div className="flex items-center gap-4 rounded-2xl bg-red-50 p-6">
          <XCircle size={30} className="shrink-0 text-red-600" />
          <div>
            {loading ? <div className="h-8 w-12 animate-pulse rounded-lg bg-red-100" /> : (
              <h2 className="text-3xl font-bold text-red-800">{summary?.absent_students ?? 0}</h2>
            )}
            <p className="text-sm text-red-700">Absent</p>
          </div>
        </div>
      </div>

      <AttendanceTable students={loading ? [] : summary?.students ?? []} loading={loading} />
    </Layout>
  );
}
