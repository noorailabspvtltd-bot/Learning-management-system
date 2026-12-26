import { isAxiosError } from "axios";
import { ArrowLeft, Download, Save } from "lucide-react";
import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getAssignment, gradeSubmission } from "../../api/assignmentApi";
import { getApiErrorMessage } from "../../api/client";
import type { Assignment } from "../../types/assignment";

// The server answers a bad grade with {"marks": "..."}: show that text as it is.
function gradeErrorMessage(error: unknown) {
  if (isAxiosError(error)) {
    const marks: unknown = (error.response?.data as { marks?: unknown } | undefined)?.marks;
    const text = Array.isArray(marks) ? marks.join(" ") : marks;
    if (typeof text === "string" && text) return text;
  }
  return getApiErrorMessage(error);
}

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

export default function AssignmentSubmissions() {
  const { id } = useParams();
  const assignmentId = Number(id);
  const [assignment, setAssignment] = useState<Assignment | null>(null);
  const [marks, setMarks] = useState<Record<number, string>>({});
  const [feedback, setFeedback] = useState<Record<number, string>>({});
  const [errors, setErrors] = useState<Record<number, string>>({});
  const [savedIds, setSavedIds] = useState<number[]>([]);
  const [loadError, setLoadError] = useState("");

  useEffect(() => {
    getAssignment(assignmentId)
      .then(({ data }) => {
        setAssignment(data);
        setMarks(Object.fromEntries(data.submissions.map((submission) => [
          submission.id,
          submission.marks === null ? "" : String(submission.marks),
        ])));
        setFeedback(Object.fromEntries(data.submissions.map((submission) => [
          submission.id,
          submission.feedback,
        ])));
      })
      .catch(() => setLoadError("Could not load submissions."));
  }, [assignmentId]);

  if (!assignment && loadError) {
    return (
      <>
        <p role="alert" className="text-sm text-red-600">
          Assignment not found.
        </p>
        <Link
          to="/trainer/assignments"
          className="mt-3 inline-block text-sm font-semibold text-purple-700"
        >
          Back to assignments
        </Link>
      </>
    );
  }
  if (!assignment) return <><p className="text-sm text-[#6c6680]">Loading submissions...</p></>;

  const handleGrade = async (submissionId: number) => {
    const markValue = marks[submissionId] ?? "";
    if (markValue.trim() === "") {
      setErrors((current) => ({
        ...current,
        [submissionId]: "Enter a mark for this submission.",
      }));
      return;
    }
    const markNumber = Number(markValue);
    if (Number.isNaN(markNumber) || markNumber < 0 || markNumber > assignment.max_marks) {
      setErrors((current) => ({
        ...current,
        [submissionId]: `Marks must be between 0 and ${assignment.max_marks}.`,
      }));
      return;
    }

    try {
      const response = await gradeSubmission(
        assignment.id,
        submissionId,
        markNumber,
        feedback[submissionId] ?? "",
      );
      setErrors((current) => {
        const next = { ...current };
        delete next[submissionId];
        return next;
      });
      setSavedIds((current) =>
        current.includes(submissionId) ? current : [...current, submissionId],
      );
      setAssignment((current) => current
        ? {
            ...current,
            submissions: current.submissions.map((item) =>
              item.id === submissionId ? response.data : item,
            ),
          }
        : current);
    } catch (error) {
      setErrors((current) => ({
        ...current,
        [submissionId]: gradeErrorMessage(error),
      }));
    }
  };

  const submissions = assignment.submissions;

  return (
    <>
      <Link
        to="/trainer/assignments"
        className="mb-4 inline-flex items-center gap-2 text-sm font-semibold text-purple-700 transition hover:text-purple-900"
      >
        <ArrowLeft aria-hidden="true" size={17} />
        Back to assignments
      </Link>

      <div className="mb-6">
        <p className="text-sm font-semibold text-purple-700">
          {assignment.course_name || "No course"}
        </p>
        <h1 className="mt-1 text-[32px] font-bold tracking-[-0.04em] text-[#19172c]">
          Submissions: {assignment.title}
        </h1>
        <p className="mt-1 text-sm text-[#6c6680]">
          {submissions.length} submission{submissions.length === 1 ? "" : "s"} ·
          Maximum {assignment.max_marks} marks
        </p>
        <p className="mt-1 text-sm text-[#6c6680]">
          {assignment.batch_names.length > 0
            ? assignment.batch_names.join(", ")
            : "No batches"}
        </p>
      </div>

      {submissions.length === 0 ? (
        <div className="rounded-2xl bg-white p-8 text-center shadow-[0_2px_9px_rgba(65,47,105,0.07)]">
          <p className="font-semibold text-[#35304a]">No submissions yet</p>
          <p className="mt-1 text-sm text-[#6c6680]">
            Student files will appear here after they submit this assignment.
          </p>
        </div>
      ) : (
        <div className="grid gap-4">
          {submissions.map((submission) => (
            <article
              key={submission.id}
              className="rounded-2xl bg-white p-5 shadow-[0_2px_9px_rgba(65,47,105,0.07)] sm:p-6"
            >
              <div className="flex flex-wrap items-start justify-between gap-3">
                <div>
                  <h2 className="text-lg font-bold text-[#211e31]">
                    {submission.studentName}
                  </h2>
                  <p className="mt-1 text-sm text-[#6c6680]">
                    Submitted {formatDate(submission.submittedAt)}
                  </p>
                </div>
                <span
                  className={`rounded-full px-3 py-1 text-xs font-semibold ${
                    submission.status === "graded"
                      ? "bg-[#dcf8e8] text-[#16834b]"
                      : "bg-[#fff3d6] text-[#a16207]"
                  }`}
                >
                  {submission.status === "graded" ? "Graded" : "Needs review"}
                </span>
              </div>

              <a
                href={submission.fileUrl}
                download={submission.fileName}
                className="mt-4 inline-flex items-center gap-2 rounded-lg border border-[#e5def8] px-3 py-2 text-sm font-semibold text-purple-700 transition hover:bg-purple-50"
              >
                <Download aria-hidden="true" size={16} />
                Review {submission.fileName}
              </a>

              <div className="mt-5 grid gap-4 sm:grid-cols-[minmax(120px,180px)_1fr]">
                <div>
                  <label
                    htmlFor={`marks-${submission.id}`}
                    className="text-sm font-semibold text-[#35304a]"
                  >
                    Marks (out of {assignment.max_marks})
                  </label>
                  <input
                    id={`marks-${submission.id}`}
                    type="number"
                    min={0}
                    max={assignment.max_marks}
                    step="any"
                    value={marks[submission.id] ?? ""}
                    onChange={(event) => {
                      setMarks((current) => ({
                        ...current,
                        [submission.id]: event.target.value,
                      }));
                      setSavedIds((current) =>
                        current.filter((savedId) => savedId !== submission.id),
                      );
                    }}
                    className="mt-1.5 h-11 w-full rounded-xl border border-[#e6e0f5] px-3 text-sm outline-none focus:border-purple-300 focus:ring-4 focus:ring-purple-100"
                  />
                </div>
                <div>
                  <label
                    htmlFor={`feedback-${submission.id}`}
                    className="text-sm font-semibold text-[#35304a]"
                  >
                    Feedback
                  </label>
                  <textarea
                    id={`feedback-${submission.id}`}
                    rows={3}
                    value={feedback[submission.id] ?? ""}
                    onChange={(event) => {
                      setFeedback((current) => ({
                        ...current,
                        [submission.id]: event.target.value,
                      }));
                      setSavedIds((current) =>
                        current.filter((savedId) => savedId !== submission.id),
                      );
                    }}
                    placeholder="Share helpful feedback with the student"
                    className="mt-1.5 w-full rounded-xl border border-[#e6e0f5] px-3 py-2 text-sm outline-none focus:border-purple-300 focus:ring-4 focus:ring-purple-100"
                  />
                </div>
              </div>

              {errors[submission.id] && (
                <p role="alert" className="mt-3 text-sm font-medium text-red-600">
                  {errors[submission.id]}
                </p>
              )}
              {savedIds.includes(submission.id) && (
                <p role="status" className="mt-3 text-sm font-medium text-green-700">
                  Grade and feedback saved.
                </p>
              )}
              <button
                type="button"
                onClick={() => handleGrade(submission.id)}
                className="mt-4 inline-flex h-10 items-center gap-2 rounded-xl bg-purple-600 px-4 text-sm font-semibold text-white transition hover:bg-purple-700 focus:outline-none focus:ring-4 focus:ring-purple-200"
              >
                <Save aria-hidden="true" size={16} />
                Save grade
              </button>
            </article>
          ))}
        </div>
      )}
    </>
  );
}
