import { useEffect, useState } from "react";
import { Download, Users, CheckCircle, XCircle } from "lucide-react";
import type { Batch } from "../../types/batch";
import type { AttendanceDashboard, AttendanceReport } from "../../types/attendance";
import { getApiErrorMessage, getBatches } from "../../services/batches";
import {
  downloadAttendanceExport,
  getAttendanceDashboard,
  getAttendanceReport,
} from "../../services/attendance";
import Layout from "../../components/Layout";
import AttendanceTable from "../../components/attendance/AttendanceTable";

function currentMonth() {
  const date = new Date();
  return `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`;
}

function getMonthOptions() {
  const now = new Date();
  return Array.from({ length: 12 }, (_, index) => {
    const date = new Date(now.getFullYear(), now.getMonth() - index, 1);
    const value = `${date.getFullYear()}-${String(date.getMonth() + 1).padStart(2, "0")}`;
    return {
      value,
      label: date.toLocaleDateString(undefined, { month: "short", year: "numeric" }),
    };
  });
}

const monthOptions = getMonthOptions();

export default function Attendance() {
  const [batches, setBatches] = useState<Batch[]>([]);
  const [selectedBatch, setSelectedBatch] = useState("");
  const [selectedMonth, setSelectedMonth] = useState(currentMonth);
  const [dashboard, setDashboard] = useState<AttendanceDashboard | null>(null);
  const [report, setReport] = useState<AttendanceReport | null>(null);
  const [loadingBatches, setLoadingBatches] = useState(true);
  const [loadedFilterKey, setLoadedFilterKey] = useState("");
  const [error, setError] = useState("");
  const [exporting, setExporting] = useState(false);
  const filterKey = `${selectedBatch}:${selectedMonth}`;
  const loadingReport = Boolean(selectedBatch) && loadedFilterKey !== filterKey;

  useEffect(() => {
    const controller = new AbortController();
    getBatches(controller.signal)
      .then((results) => {
        setBatches(results);
        setSelectedBatch((current) => current || (results[0] ? String(results[0].id) : ""));
      })
      .catch((loadError: unknown) => {
        if (!controller.signal.aborted) setError(getApiErrorMessage(loadError));
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadingBatches(false);
      });
    return () => controller.abort();
  }, []);

  useEffect(() => {
    if (!selectedBatch) {
      return;
    }

    const controller = new AbortController();
    Promise.all([
      getAttendanceDashboard({
        batch: Number(selectedBatch),
        month: selectedMonth,
        signal: controller.signal,
      }),
      getAttendanceReport({
        batch: Number(selectedBatch),
        month: selectedMonth,
        signal: controller.signal,
      }),
    ])
      .then(([dashboardResult, reportResult]) => {
        setDashboard(dashboardResult);
        setReport(reportResult);
      })
      .catch((loadError: unknown) => {
        if (!controller.signal.aborted) {
          setDashboard(null);
          setReport(null);
          setError(getApiErrorMessage(loadError));
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadedFilterKey(filterKey);
      });
    return () => controller.abort();
  }, [filterKey, selectedBatch, selectedMonth]);

  async function exportReport() {
    if (!selectedBatch) return;
    setExporting(true);
    setError("");
    try {
      const blob = await downloadAttendanceExport({
        batch: Number(selectedBatch),
        month: selectedMonth,
      });
      const url = URL.createObjectURL(blob);
      const link = document.createElement("a");
      link.href = url;
      link.download = `attendance-${selectedBatch}-${selectedMonth}.xlsx`;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(url), 1000);
    } catch (exportError: unknown) {
      setError(getApiErrorMessage(exportError));
    } finally {
      setExporting(false);
    }
  }

  const averageAttendance = dashboard?.average_attendance ?? 0;
  const attendanceTrend = dashboard?.attendance_trend ?? 0;

  return (
    <Layout>
      <h1 className="mb-7 text-[34px] font-bold tracking-[-0.045em] text-[#19172c]">
        Attendance
      </h1>

      <div className="mb-6 flex flex-wrap items-center justify-between gap-4">
        <div className="flex flex-wrap gap-3">
          <select
            aria-label="Batch"
            value={selectedBatch}
            onChange={(event) => {
              setError("");
              setSelectedBatch(event.target.value);
            }}
            disabled={loadingBatches || batches.length === 0}
            className="h-11 rounded-xl border border-[#e6e0f5] bg-white px-4 text-sm font-semibold text-[#35304a]"
          >
            {batches.map((batch) => (
              <option key={batch.id} value={batch.id}>
                {batch.name}
              </option>
            ))}
          </select>

          <select
            aria-label="Month"
            value={selectedMonth}
            onChange={(event) => {
              setError("");
              setSelectedMonth(event.target.value);
            }}
            className="h-11 rounded-xl border border-[#e6e0f5] bg-white px-4 text-sm font-semibold text-[#35304a]"
          >
            {monthOptions.map((month) => (
              <option key={month.value} value={month.value}>
                {month.label}
              </option>
            ))}
          </select>
        </div>

        <button
          type="button"
          onClick={exportReport}
          disabled={!selectedBatch || loadingReport || exporting}
          className="inline-flex h-11 items-center gap-2 rounded-xl border border-[#e5def8] bg-white px-4 text-sm font-semibold text-purple-700 shadow-sm hover:bg-purple-50 disabled:cursor-not-allowed disabled:opacity-60"
        >
          <Download size={17} />
          {exporting ? "Exporting…" : "Export"}
        </button>
      </div>

      {error && (
        <p className="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">
          {error}
        </p>
      )}
      {!loadingBatches && batches.length === 0 && !error && (
        <p className="mb-5 rounded-xl bg-white px-4 py-6 text-sm text-[#625a7b]">
          No batches are available for attendance.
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
              {loadingReport ? (
                <div className="h-10 w-16 animate-pulse rounded-lg bg-[#e9e3f8]" />
              ) : (
                <h2 className="text-4xl font-bold text-[#19172c]">
                  {averageAttendance}%
                </h2>
              )}
              <p className="text-sm font-semibold text-[#625a7b]">Average</p>
              {!loadingReport && (
                <p
                  className={`mt-0.5 text-xs font-semibold ${
                    attendanceTrend > 0
                      ? "text-green-700"
                      : attendanceTrend < 0
                        ? "text-red-700"
                        : "text-[#625a7b]"
                  }`}
                  aria-label={`Attendance trend ${attendanceTrend >= 0 ? "up" : "down"} ${Math.abs(attendanceTrend)} percent`}
                >
                  {attendanceTrend > 0
                    ? `↑ +${attendanceTrend}%`
                    : attendanceTrend < 0
                      ? `↓ ${attendanceTrend}%`
                      : "— 0%"}
                </p>
              )}
            </div>
          </div>
        </div>

        <div className="flex items-center gap-4 rounded-2xl bg-[#f0eafe] p-6">
          <Users size={30} className="shrink-0 text-purple-600" />
          <div>
            {loadingReport ? (
              <div className="h-8 w-12 animate-pulse rounded-lg bg-[#ddd3ef]" />
            ) : (
              <h2 className="text-3xl font-bold text-[#19172c]">
                {dashboard?.total_students ?? 0}
              </h2>
            )}
            <p className="text-sm text-[#625a7b]">Total Students</p>
          </div>
        </div>

        <div className="flex items-center gap-4 rounded-2xl bg-green-50 p-6">
          <CheckCircle size={30} className="shrink-0 text-green-600" />
          <div>
            {loadingReport ? (
              <div className="h-8 w-12 animate-pulse rounded-lg bg-green-100" />
            ) : (
              <h2 className="text-3xl font-bold text-green-800">
                {dashboard?.present_students ?? 0}
              </h2>
            )}
            <p className="text-sm text-green-700">Present</p>
          </div>
        </div>

        <div className="flex items-center gap-4 rounded-2xl bg-red-50 p-6">
          <XCircle size={30} className="shrink-0 text-red-600" />
          <div>
            {loadingReport ? (
              <div className="h-8 w-12 animate-pulse rounded-lg bg-red-100" />
            ) : (
              <h2 className="text-3xl font-bold text-red-800">
                {dashboard?.absent_students ?? 0}
              </h2>
            )}
            <p className="text-sm text-red-700">Absent</p>
          </div>
        </div>
      </div>

      <AttendanceTable
        students={loadingReport ? [] : report?.students ?? []}
        loading={loadingReport}
      />
    </Layout>
  );
}
