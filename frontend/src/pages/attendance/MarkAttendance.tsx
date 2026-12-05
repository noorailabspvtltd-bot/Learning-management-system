import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import Layout from "../../components/Layout";
import { getApiErrorMessage } from "../../services/api";
import { bulkMarkAttendance, getStudents } from "../../services/attendance";
import type { Student } from "../../types/attendance";

type AttendanceStatus = "PRESENT" | "ABSENT";

export default function MarkAttendance() {
  const [students, setStudents] = useState<Student[]>([]);
  const [statuses, setStatuses] = useState<Record<number, AttendanceStatus>>({});
  const [remarks, setRemarks] = useState<Record<number, string>>({});
  const [date, setDate] = useState(() => new Date().toISOString().slice(0, 10));
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    getStudents(controller.signal)
      .then((results) => {
        setStudents(results);
        setStatuses(Object.fromEntries(results.map((student) => [student.id, "PRESENT"])));
      })
      .catch((loadError: unknown) => {
        if (!controller.signal.aborted) setError(getApiErrorMessage(loadError));
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, []);

  async function submitAttendance() {
    setSubmitting(true);
    setError("");
    setSuccess("");
    try {
      await bulkMarkAttendance({
        date,
        records: students.map((student) => ({
          student: student.id,
          status: statuses[student.id] ?? "PRESENT",
          remarks: remarks[student.id] ?? "",
        })),
      });
      setSuccess("Attendance saved successfully.");
    } catch (submitError: unknown) {
      setError(getApiErrorMessage(submitError));
    } finally {
      setSubmitting(false);
    }
  }

  return (
    <Layout>
      <div className="mb-7 flex flex-wrap items-center justify-between gap-4">
        <h1 className="text-[34px] font-bold tracking-[-0.045em] text-[#19172c]">
          Mark Attendance
        </h1>
        <Link
          to="/attendance"
          className="inline-flex h-11 items-center rounded-xl border border-[#e5def8] bg-white px-4 text-sm font-semibold text-purple-700"
        >
          Back to Attendance
        </Link>
      </div>

      {error && (
        <p className="mb-5 rounded-xl border border-red-200 bg-red-50 px-4 py-3 text-sm text-red-700" role="alert">
          {error}
        </p>
      )}
      {success && (
        <p className="mb-5 rounded-xl border border-green-200 bg-green-50 px-4 py-3 text-sm text-green-700" role="status">
          {success}
        </p>
      )}

      <div className="mb-6 flex items-center gap-3">
        <label htmlFor="attendance-date" className="text-sm font-semibold text-[#51496b]">
          Date
        </label>
        <input
          id="attendance-date"
          type="date"
          value={date}
          onChange={(event) => setDate(event.target.value)}
          className="h-11 rounded-xl border border-[#e6e0f5] bg-white px-4 text-sm font-semibold text-[#35304a]"
        />
      </div>

      <div className="overflow-x-auto rounded-2xl bg-[#f1edfb] p-3">
        <table className="w-full min-w-[700px] border-separate border-spacing-y-2 text-left">
          <thead className="text-sm font-semibold text-[#51496b]">
            <tr>
              <th className="rounded-l-xl bg-[#e9e3f8] px-4 py-4">Student</th>
              <th className="bg-[#e9e3f8] px-4 py-4">Status</th>
              <th className="rounded-r-xl bg-[#e9e3f8] px-4 py-4">Remarks</th>
            </tr>
          </thead>
          <tbody>
            {loading && [1, 2, 3].map((row) => (
              <tr key={row} className="bg-white">
                <td className="rounded-l-xl px-4 py-5"><div className="h-4 w-36 animate-pulse rounded bg-[#e9e3f8]" /></td>
                <td className="px-4 py-5"><div className="h-9 w-48 animate-pulse rounded-lg bg-[#e9e3f8]" /></td>
                <td className="rounded-r-xl px-4 py-5"><div className="h-9 w-full animate-pulse rounded-lg bg-[#e9e3f8]" /></td>
              </tr>
            ))}
            {!loading && students.length === 0 && (
              <tr className="bg-white text-sm text-[#4c485e]">
                <td colSpan={3} className="rounded-xl px-4 py-8 text-center">No active students found.</td>
              </tr>
            )}
            {students.map((student) => (
              <tr key={student.id} className="bg-white text-sm text-[#4c485e]">
                <td className="rounded-l-xl px-4 py-4 font-semibold text-[#211e31]">
                  {student.first_name} {student.last_name}
                </td>
                <td className="px-4 py-4">
                  <select
                    aria-label={`Status for ${student.first_name} ${student.last_name}`}
                    value={statuses[student.id] ?? "PRESENT"}
                    onChange={(event) => setStatuses((current) => ({
                      ...current,
                      [student.id]: event.target.value as AttendanceStatus,
                    }))}
                    className="h-10 rounded-lg border border-[#e6e0f5] bg-white px-3 font-semibold"
                  >
                    <option value="PRESENT">Present</option>
                    <option value="ABSENT">Absent</option>
                  </select>
                </td>
                <td className="rounded-r-xl px-4 py-4">
                  <input
                    aria-label={`Remarks for ${student.first_name} ${student.last_name}`}
                    value={remarks[student.id] ?? ""}
                    onChange={(event) => setRemarks((current) => ({
                      ...current,
                      [student.id]: event.target.value,
                    }))}
                    placeholder="Optional remarks"
                    className="h-10 w-full rounded-lg border border-[#e6e0f5] px-3 outline-none focus:border-purple-300"
                  />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <button
        type="button"
        onClick={submitAttendance}
        disabled={loading || submitting || students.length === 0}
        className="mt-6 h-11 rounded-xl bg-purple-600 px-5 text-sm font-semibold text-white disabled:cursor-not-allowed disabled:opacity-60"
      >
        {submitting ? "Saving…" : "Submit Attendance"}
      </button>
    </Layout>
  );
}
