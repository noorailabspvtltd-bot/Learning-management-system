import { ArrowLeft, Download, UploadCloud } from "lucide-react";
import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getAssignments, submitAssignment } from "../../api/assignmentApi";
import { getStudents } from "../../api/studentApi";
import { getBatches } from "../../services/batches";
import type { Student } from "../../types/student";
import type { Assignment } from "../../types/assignment";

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

function getStudentSubmission(assignment: Assignment, studentId: number) {
  return assignment.submissions.find(
    (submission) => submission.studentId === studentId,
  );
}

export default function StudentAssignments() {
  const [students, setStudents] = useState<Student[]>([]);
  const [batches, setBatches] = useState<Awaited<ReturnType<typeof getBatches>>>([]);
  const [assignments, setAssignments] = useState<Assignment[]>([]);
  const [studentId, setStudentId] = useState(0);
  const [selectedFiles, setSelectedFiles] = useState<Record<number, File>>({});
  const [errors, setErrors] = useState<Record<number, string>>({});
  const [loadError, setLoadError] = useState("");
  const student = students.find((item) => item.id === studentId);
  const selectedStudentRecordId = student?.id;
  const now = Date.now();

  useEffect(() => {
    Promise.all([getStudents(1, ""), getAssignments(), getBatches()])
      .then(([studentResponse, assignmentResponse, batchRows]) => {
        const studentRows = studentResponse.data.results;
        setStudents(studentRows);
        setAssignments(assignmentResponse.data.results);
        setBatches(batchRows);
        if (studentRows[0]?.id) setStudentId(studentRows[0].id);
      })
      .catch(() => setLoadError("Could not load assignment data."));
  }, []);

  const visibleAssignments = assignments.filter(
    (assignment) =>
      selectedStudentRecordId !== undefined &&
      assignment.status === "published" &&
      assignment.batches.some((batchId) =>
        batches.some(
          (batch) =>
            batch.id === batchId &&
            batch.students?.includes(selectedStudentRecordId),
        ),
      ),
  );

  const handleSubmit = async (assignment: Assignment) => {
    if (!student || student.id === undefined) return;
    const file = selectedFiles[assignment.id];
    if (!file) {
      setErrors((current) => ({
        ...current,
        [assignment.id]: "Choose a file before submitting.",
      }));
      return;
    }

    try {
      await submitAssignment(assignment.id, student.id, file);
      const refreshed = await getAssignments();
      setAssignments(refreshed.data.results);
      setSelectedFiles((current) => {
        const next = { ...current };
        delete next[assignment.id];
        return next;
      });
      setErrors((current) => {
        const next = { ...current };
        delete next[assignment.id];
        return next;
      });
    } catch (error) {
      setErrors((current) => ({
        ...current,
        [assignment.id]:
          error instanceof Error ? error.message : "Could not submit this file.",
      }));
    }
  };

  return (
    <>
      <div className="mb-6 flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-[34px] font-bold tracking-[-0.045em] text-[#19172c]">
            My Assignments
          </h1>
          <p className="mt-1 text-sm text-[#6c6680]">
            View published work, submit files, and check your results.
          </p>
        </div>
        <Link
          to="/trainer/assignments"
          className="inline-flex h-10 items-center gap-2 rounded-xl border border-[#e5def8] bg-white px-3 text-sm font-semibold text-purple-700 transition hover:bg-purple-50"
        >
          <ArrowLeft aria-hidden="true" size={16} />
          Trainer workspace
        </Link>
      </div>

      <div className="mb-5 max-w-sm rounded-2xl bg-white p-4 shadow-[0_2px_9px_rgba(65,47,105,0.07)]">
        <label
          htmlFor="demo-student"
          className="text-sm font-semibold text-[#35304a]"
        >
          Demo student
        </label>
        <select
          id="demo-student"
          value={studentId}
          onChange={(event) => setStudentId(Number(event.target.value))}
          className="mt-2 h-11 w-full rounded-xl border border-[#e6e0f5] bg-white px-3 text-sm text-[#302b42] outline-none focus:border-purple-300 focus:ring-4 focus:ring-purple-100"
        >
          {students.map((item) => (
            <option key={item.id} value={item.id}>
              {item.first_name} {item.last_name}
            </option>
          ))}
        </select>
        <p className="mt-2 text-xs text-[#777184]">
          Demo student selector; data is loaded from the LMS backend.
        </p>
      </div>

      {!student && (
        <p role="alert" className="rounded-xl bg-red-50 p-4 text-sm text-red-700">
          No demo student is available.
        </p>
      )}

      {loadError && (
        <p role="alert" className="mb-4 rounded-xl bg-red-50 p-4 text-sm text-red-700">
          {loadError}
        </p>
      )}

      {student && visibleAssignments.length === 0 && (
        <div className="rounded-2xl bg-white p-8 text-center shadow-[0_2px_9px_rgba(65,47,105,0.07)]">
          <p className="font-semibold text-[#35304a]">No assignments yet</p>
          <p className="mt-1 text-sm text-[#6c6680]">
            Published assignments will appear here.
          </p>
        </div>
      )}

      <div className="grid gap-4">
        {student &&
          visibleAssignments.map((assignment) => {
            const submission =
              student.id === undefined
                ? undefined
                : getStudentSubmission(assignment, student.id);
            const isUpcoming =
              new Date(assignment.posting_date).getTime() > now;
            const isPastDue = new Date(assignment.due_date).getTime() < now;
            const canSubmit =
              !isUpcoming &&
              !isPastDue &&
              assignment.status === "published";
            const badge = isUpcoming
              ? "Upcoming"
              : submission?.status === "graded"
                ? "Graded"
                : submission
                  ? "Submitted"
                  : isPastDue
                    ? "Closed"
                    : "Open";

            return (
              <article
                key={assignment.id}
                className="rounded-2xl bg-white p-5 shadow-[0_2px_9px_rgba(65,47,105,0.07)] sm:p-6"
              >
                <div className="flex flex-wrap items-start justify-between gap-3">
                  <div>
                    <p className="text-sm font-semibold text-purple-700">
                      {assignment.course_name || "No course"}
                    </p>
                    <h2 className="mt-1 text-xl font-bold text-[#211e31]">
                      {assignment.title}
                    </h2>
                  </div>
                  <span className="rounded-full bg-[#f1edfb] px-3 py-1 text-xs font-semibold text-[#51496b]">
                    {badge}
                  </span>
                </div>

                <p className="mt-3 text-sm leading-6 text-[#625d72]">
                  {assignment.description}
                </p>
                <div className="mt-3 flex flex-wrap gap-x-6 gap-y-2 text-sm text-[#625d72]">
                  <p>
                    <span className="font-semibold text-[#35304a]">Due: </span>
                    {formatDate(assignment.due_date)}
                  </p>
                  <p>
                    <span className="font-semibold text-[#35304a]">Maximum marks: </span>
                    {assignment.max_marks}
                  </p>
                </div>

                {isUpcoming ? (
                  <p className="mt-4 rounded-xl bg-amber-50 p-3 text-sm text-amber-800">
                    Instructions and submission will be available from{" "}
                    {formatDate(assignment.posting_date)}.
                  </p>
                ) : (
                  <>
                    <div className="mt-4 rounded-xl bg-[#faf9fe] p-4">
                      <h3 className="text-sm font-semibold text-[#35304a]">
                        Instructions
                      </h3>
                      <p className="mt-1 whitespace-pre-wrap text-sm leading-6 text-[#625d72]">
                        {assignment.instructions}
                      </p>
                    </div>

                    {assignment.attachments.length > 0 && (
                      <div className="mt-4">
                        <h3 className="text-sm font-semibold text-[#35304a]">
                          Assignment files
                        </h3>
                        <ul className="mt-2 flex flex-wrap gap-2">
                          {assignment.attachments.map((attachment) => (
                            <li key={attachment.id}>
                              <a
                                href={attachment.url}
                                download={attachment.name}
                                className="inline-flex items-center gap-2 rounded-lg border border-[#e5def8] px-3 py-2 text-sm font-medium text-purple-700 hover:bg-purple-50"
                              >
                                <Download aria-hidden="true" size={15} />
                                {attachment.name}
                              </a>
                            </li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {submission && (
                      <div className="mt-4 rounded-xl border border-[#e7e1f1] p-4">
                        <p className="text-sm font-semibold text-[#35304a]">
                          Submission {submission.status === "graded" ? "graded" : "received"}
                        </p>
                        <p className="mt-1 text-sm text-[#625d72]">
                          Submitted {formatDate(submission.submittedAt)}
                        </p>
                        <a
                          href={submission.fileUrl}
                          download={submission.fileName}
                          className="mt-2 inline-flex items-center gap-2 text-sm font-semibold text-purple-700 hover:underline"
                        >
                          <Download aria-hidden="true" size={15} />
                          {submission.fileName}
                        </a>
                        {submission.status === "graded" && (
                          <div className="mt-4 rounded-lg bg-[#f1edfb] p-3">
                            <p className="font-semibold text-[#35304a]">
                              Your result: {submission.marks} / {assignment.max_marks}
                            </p>
                            <p className="mt-1 whitespace-pre-wrap text-sm text-[#625d72]">
                              {submission.feedback || "No written feedback provided."}
                            </p>
                          </div>
                        )}
                      </div>
                    )}

                    {canSubmit ? (
                      <div className="mt-4">
                        <label
                          htmlFor={`submission-${assignment.id}`}
                          className="block text-sm font-semibold text-[#35304a]"
                        >
                          {submission ? "Replace your file" : "Upload your work"}
                        </label>
                        <div className="mt-2 flex flex-col gap-3 sm:flex-row sm:items-center">
                          <input
                            id={`submission-${assignment.id}`}
                            type="file"
                            onChange={(event) => {
                              const file = event.currentTarget.files?.[0];
                              if (file) {
                                setSelectedFiles((current) => ({
                                  ...current,
                                  [assignment.id]: file,
                                }));
                              }
                            }}
                            className="block w-full text-sm text-[#625d72] file:mr-3 file:rounded-lg file:border-0 file:bg-purple-50 file:px-3 file:py-2 file:text-sm file:font-semibold file:text-purple-700 hover:file:bg-purple-100 sm:max-w-md"
                          />
                          <button
                            type="button"
                            onClick={() => handleSubmit(assignment)}
                            className="inline-flex h-10 shrink-0 items-center justify-center gap-2 rounded-xl bg-purple-600 px-4 text-sm font-semibold text-white transition hover:bg-purple-700 focus:outline-none focus:ring-4 focus:ring-purple-200"
                          >
                            <UploadCloud aria-hidden="true" size={16} />
                            {submission ? "Submit replacement" : "Submit assignment"}
                          </button>
                        </div>
                        {selectedFiles[assignment.id] && (
                          <p className="mt-2 text-xs text-[#777184]">
                            Selected: {selectedFiles[assignment.id].name}
                          </p>
                        )}
                        {errors[assignment.id] && (
                          <p role="alert" className="mt-2 text-sm text-red-600">
                            {errors[assignment.id]}
                          </p>
                        )}
                        <p className="mt-2 text-xs text-[#777184]">
                          The selected file is uploaded securely to the LMS server.
                        </p>
                      </div>
                    ) : (
                      !submission && (
                        <p className="mt-4 rounded-xl bg-[#f8f6fc] p-3 text-sm text-[#625d72]">
                          The submission window is closed.
                        </p>
                      )
                    )}
                  </>
                )}
              </article>
            );
          })}
      </div>
    </>
  );
}
