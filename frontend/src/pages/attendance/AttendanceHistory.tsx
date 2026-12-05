import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Layout from "../../components/Layout";
import { getApiErrorMessage } from "../../services/api";
import { getAttendanceHistory } from "../../services/attendance";
import type { AttendanceRecord } from "../../types/attendance";

export default function AttendanceHistory() {
  const [records, setRecords] = useState<AttendanceRecord[]>([]);
  const [count, setCount] = useState(0);
  const [page, setPage] = useState(1);
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<"" | "PRESENT" | "ABSENT">("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    getAttendanceHistory({
      status: status || undefined,
      search: search || undefined,
      page,
      signal: controller.signal,
    })
      .then((result) => {
        setRecords(result.results);
        setCount(result.count);
      })
      .catch((loadError: unknown) => {
        if (!controller.signal.aborted) setError(getApiErrorMessage(loadError));
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [page, search, status]);

  return (
    <Layout>
      <div className="mb-7 flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-[34px] font-bold tracking-[-0.045em] text-[#19172c]">
          Attendance History
        </h1>
        <Link
          to="/attendance"
          className="inline-flex h-11 items-center rounded-xl border border-[#e5def8] bg-white px-4 text-sm font-semibold text-purple-700"
        >
          Back to Attendance
        </Link>
      </div>

      <div className="mb-6 flex flex-wrap gap-3">
        <input
          value={search}
          onChange={(event) => {
            setPage(1);
            setLoading(true);
            setError("");
            setSearch(event.target.value);
          }}
          placeholder="Search student..."
          className="h-11 w-64 rounded-xl border border-[#e6e0f5] bg-white px-4 text-sm"
        />
        <select
          aria-label="Attendance status"
          value={status}
          onChange={(event) => {
            setPage(1);
            setLoading(true);
            setError("");
            setStatus(event.target.value as "" | "PRESENT" | "ABSENT");
          }}
          className="h-11 rounded-xl border border-[#e6e0f5] bg-white px-4 text-sm font-semibold"
        >
          <option value="">All statuses</option>
          <option value="PRESENT">Present</option>
          <option value="ABSENT">Absent</option>
        </select>
      </div>

      {error && (
        <p className="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">
          {error}
        </p>
      )}

      <div className="overflow-x-auto rounded-2xl bg-[#f1edfb] p-3">
        <table className="w-full min-w-[800px] border-separate border-spacing-y-2 text-left">
          <thead className="text-sm font-semibold text-[#51496b]">
            <tr>
              <th className="rounded-l-xl bg-[#e9e3f8] px-4 py-4">Student</th>
              <th className="bg-[#e9e3f8] px-4 py-4">Date</th>
              <th className="bg-[#e9e3f8] px-4 py-4">Status</th>
              <th className="bg-[#e9e3f8] px-4 py-4">Remarks</th>
              <th className="rounded-r-xl bg-[#e9e3f8] px-4 py-4">Marked By</th>
            </tr>
          </thead>
          <tbody>
            {loading && [1, 2, 3].map((row) => (
              <tr key={row} className="bg-white">
                {[1, 2, 3, 4, 5].map((cell) => (
                  <td key={cell} className="px-4 py-5"><div className="h-4 w-24 animate-pulse rounded bg-[#e9e3f8]" /></td>
                ))}
              </tr>
            ))}
            {!loading && records.length === 0 && (
              <tr className="bg-white text-sm text-[#4c485e]">
                <td colSpan={5} className="rounded-xl px-4 py-8 text-center">
                  No attendance records found.
                </td>
              </tr>
            )}
            {records.map((record) => (
              <tr key={record.id} className="bg-white text-sm text-[#4c485e]">
                <td className="rounded-l-xl px-4 py-4 font-semibold text-[#211e31]">{record.student_name}</td>
                <td className="px-4 py-4">{record.date}</td>
                <td className="px-4 py-4">
                  <span className={`rounded-full px-3 py-1 text-xs font-semibold ${
                    record.status === "PRESENT"
                      ? "bg-green-100 text-green-700"
                      : "bg-red-100 text-red-700"
                  }`}>
                    {record.status}
                  </span>
                </td>
                <td className="px-4 py-4">{record.remarks || "—"}</td>
                <td className="rounded-r-xl px-4 py-4">{record.marked_by_name || "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-5 flex items-center justify-between">
        <p className="text-sm text-[#625a7b]">{count} record(s)</p>
        <div className="flex gap-2">
          <button
            type="button"
            disabled={page === 1}
            onClick={() => {
              setLoading(true);
              setError("");
              setPage((value) => value - 1);
            }}
            className="h-10 rounded-xl border border-[#e5def8] bg-white px-4 text-sm font-semibold text-purple-700 disabled:opacity-50"
          >
            Previous
          </button>
          <button
            type="button"
            disabled={page * 10 >= count}
            onClick={() => {
              setLoading(true);
              setError("");
              setPage((value) => value + 1);
            }}
            className="h-10 rounded-xl border border-[#e5def8] bg-white px-4 text-sm font-semibold text-purple-700 disabled:opacity-50"
          >
            Next
          </button>
        </div>
      </div>
    </Layout>
  );
}
