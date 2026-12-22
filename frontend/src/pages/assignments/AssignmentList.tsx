import { ClipboardCheck, Lock, Pencil, Plus, Search, Trash2 } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import {
  closeAssignment,
  deleteAssignment,
  getAssignments,
} from "../../api/assignmentApi";
import type { Assignment, AssignmentStatus } from "../../types/assignment";

const statusStyles: Record<AssignmentStatus, string> = {
  published: "bg-[#dcf8e8] text-[#16834b]",
  draft: "bg-[#f1f0f5] text-[#777184]",
  closed: "bg-[#fff3d6] text-[#a16207]",
};

function formatDate(iso: string) {
  const date = new Date(iso);
  return Number.isNaN(date.getTime())
    ? "Not set"
    : date.toLocaleString("en-GB", {
        day: "2-digit",
        month: "short",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      });
}

export default function AssignmentList() {
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [search, setSearch] = useState("");
  const [batch, setBatch] = useState("All Batches");
  const [actionError, setActionError] = useState("");

  useEffect(() => {
    getAssignments()
      .then((response) => setAssignments(response.data.results))
      .catch(() => setActionError("Could not load assignments from the server."))
  }, []);

  const batches = Array.from(
    new Map(
      assignments.flatMap((assignment) =>
        assignment.batches.map((id, index) => [
          id,
          assignment.batch_names[index] ?? `Batch ${id}`,
        ]),
      ),
    ),
  );

  const visible = assignments.filter((assignment) => {
    const matchesBatch =
      batch === "All Batches" || assignment.batches.includes(Number(batch));
    const query = search.trim().toLowerCase();
    const matchesSearch =
      !query ||
      assignment.title.toLowerCase().includes(query) ||
      (assignment.course_name ?? "").toLowerCase().includes(query) ||
      assignment.instructions.toLowerCase().includes(query);
    return matchesBatch && matchesSearch;
  });

  const handleDelete = async (id: number) => {
    if (!confirm("Delete this assignment and its submissions?")) return;
    try {
      await deleteAssignment(id);
      setAssignments((current) => current.filter((item) => item.id !== id));
    } catch {
      setActionError("Could not delete assignment.");
    }
  };

  const handleClose = async (id: number) => {
    setActionError("");
    try {
      const response = await closeAssignment(id);
      setAssignments((current) =>
        current.map((item) => (item.id === id ? response.data : item)),
      );
    } catch (error) {
      setActionError(
        error instanceof Error ? error.message : "Could not close assignment.",
      );
    }
  };

  return (
    <>
      <div className="mb-7 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-[34px] font-bold tracking-[-0.045em] text-[#19172c]">
            Assignments
          </h1>
          <p className="mt-1 text-sm text-[#6c6680]">
            Create work, track submissions, and review student progress.
          </p>
        </div>
        <Link
          to="/trainer/assignments/new"
          className="inline-flex h-11 items-center gap-2 rounded-xl bg-purple-600 px-4 text-sm font-semibold text-white shadow-[0_5px_14px_rgba(126,34,206,0.18)] transition hover:bg-purple-700 focus:outline-none focus:ring-4 focus:ring-purple-200"
        >
          <Plus aria-hidden="true" size={18} strokeWidth={2.5} />
          Create Assignment
        </Link>
      </div>

      <div className="mb-5 flex flex-wrap items-center gap-3">
        <label className="min-w-[210px] flex-1 sm:flex-none">
          <span className="sr-only">Filter by batch</span>
          <select
            value={batch}
            onChange={(event) => setBatch(event.target.value)}
            className="h-11 w-full rounded-xl border border-[#e6e0f5] bg-white px-4 text-sm font-semibold text-[#35304a] outline-none focus:border-purple-300 focus:ring-4 focus:ring-purple-100 sm:w-auto"
          >
            <option>All Batches</option>
            {batches.map(([id, name]) => (
              <option key={id} value={id}>{name}</option>
            ))}
          </select>
        </label>

        <label className="relative min-w-[240px] flex-1">
          <span className="sr-only">Search assignments</span>
          <Search
            aria-hidden="true"
            size={18}
            className="absolute left-4 top-1/2 -translate-y-1/2 text-[#77708d]"
          />
          <input
            className="h-11 w-full rounded-xl border border-[#e6e0f5] bg-white pl-11 pr-4 text-sm text-[#302b42] outline-none placeholder:text-[#89839a] focus:border-purple-300 focus:ring-4 focus:ring-purple-100"
            placeholder="Search title, course or instructions..."
            value={search}
            onChange={(event) => setSearch(event.target.value)}
          />
        </label>
        <Link
          to="/student/assignments"
          className="inline-flex h-11 items-center rounded-xl border border-[#e5def8] bg-white px-4 text-sm font-semibold text-purple-700 transition hover:bg-purple-50"
        >
          Student preview
        </Link>
      </div>

      {actionError && (
        <p role="alert" className="mb-4 text-sm font-medium text-red-600">
          {actionError}
        </p>
      )}

      {visible.length === 0 ? (
        <div className="rounded-2xl bg-white p-8 text-center shadow-[0_2px_9px_rgba(65,47,105,0.07)]">
          <p className="font-semibold text-[#35304a]">No assignments found</p>
          <p className="mt-1 text-sm text-[#6c6680]">
            Try changing your search or batch filter.
          </p>
        </div>
      ) : (
        <div className="grid gap-4">
          {visible.map((assignment) => (
            <article
              key={assignment.id}
              className="rounded-2xl bg-white p-5 shadow-[0_2px_9px_rgba(65,47,105,0.07)] sm:p-6"
            >
              <div className="flex flex-col gap-5 lg:flex-row lg:items-start lg:justify-between">
                <div className="min-w-0 flex-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-lg font-bold text-[#211e31]">
                      {assignment.title}
                    </h2>
                    <span
                      className={`rounded-full px-3 py-1 text-xs font-semibold capitalize ${statusStyles[assignment.status]}`}
                    >
                      {assignment.status}
                    </span>
                    {assignment.legacy_links_pending && (
                      <span className="rounded-full bg-amber-100 px-3 py-1 text-xs font-semibold text-amber-900">
                        Needs links
                      </span>
                    )}
                  </div>
                  <p className="mt-1 text-sm font-medium text-purple-700">
                    {assignment.course_name || "No course"}
                  </p>
                  <p className="mt-3 max-w-3xl text-sm leading-6 text-[#625d72]">
                    {assignment.description}
                  </p>
                  <div className="mt-4 flex flex-wrap gap-2">
                    {assignment.batch_names.length > 0 ? (
                      assignment.batch_names.map((name, index) => (
                        <span
                          key={assignment.batches[index]}
                          className="rounded-full bg-[#f1edfb] px-3 py-1 text-xs font-medium text-[#51496b]"
                        >
                          {name}
                        </span>
                      ))
                    ) : (
                      <span className="text-sm text-[#777184]">No batches</span>
                    )}
                  </div>
                </div>

                <div className="grid shrink-0 gap-2 text-sm text-[#625d72] sm:grid-cols-2 lg:min-w-[280px] lg:grid-cols-1">
                  <p>
                    <span className="font-semibold text-[#35304a]">Posted: </span>
                    {formatDate(assignment.posting_date)}
                  </p>
                  <p>
                    <span className="font-semibold text-[#35304a]">Due: </span>
                    {formatDate(assignment.due_date)}
                  </p>
                  <p>
                    <span className="font-semibold text-[#35304a]">Marks: </span>
                    {assignment.max_marks}
                  </p>
                  <p>
                    <span className="font-semibold text-[#35304a]">Submissions: </span>
                    {assignment.submissions.length} / {assignment.total_students}
                  </p>
                </div>
              </div>

              <div className="mt-5 flex flex-wrap items-center gap-2 border-t border-[#f0edf5] pt-4">
                <Link
                  to={`/trainer/assignments/${assignment.id}/submissions`}
                  className="inline-flex h-9 items-center gap-2 rounded-lg bg-purple-50 px-3 text-sm font-semibold text-purple-700 transition hover:bg-purple-100"
                >
                  <ClipboardCheck aria-hidden="true" size={16} />
                  Review submissions ({assignment.submissions.length})
                </Link>
                <Link
                  aria-label={`Edit ${assignment.title}`}
                  to={`/trainer/assignments/${assignment.id}/edit`}
                  className="inline-flex h-9 items-center gap-2 rounded-lg px-3 text-sm font-semibold text-[#625d72] transition hover:bg-[#f7f4fc]"
                >
                  <Pencil aria-hidden="true" size={15} />
                  Edit
                </Link>
                {assignment.status === "published" && (
                  <button
                    type="button"
                    aria-label={`Close ${assignment.title}`}
                    onClick={() => handleClose(assignment.id)}
                    className="inline-flex h-9 items-center gap-2 rounded-lg px-3 text-sm font-semibold text-amber-700 transition hover:bg-amber-50"
                  >
                    <Lock aria-hidden="true" size={15} />
                    Close
                  </button>
                )}
                <button
                  type="button"
                  aria-label={`Delete ${assignment.title}`}
                  onClick={() => handleDelete(assignment.id)}
                  className="inline-flex h-9 items-center gap-2 rounded-lg px-3 text-sm font-semibold text-[#c34d5d] transition hover:bg-red-50"
                >
                  <Trash2 aria-hidden="true" size={15} />
                  Delete
                </button>
              </div>
            </article>
          ))}
        </div>
      )}
    </>
  );
}
