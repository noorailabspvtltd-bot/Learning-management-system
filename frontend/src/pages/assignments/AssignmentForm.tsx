import { ArrowLeft, Paperclip, X } from "lucide-react";
import { useEffect, useState } from "react";
import type { ChangeEvent, FormEvent } from "react";
import { Link, useNavigate, useParams } from "react-router-dom";
import {
  createAssignment,
  getAssignment,
  updateAssignment,
} from "../../api/assignmentApi";
import { getBatches, getCourses } from "../../api/courseApi";
import type { Batch, Course } from "../../api/courseApi";
import type {
  AssignmentAttachment,
  AssignmentStatus,
} from "../../types/assignment";

const inputClass =
  "mt-1.5 h-11 w-full rounded-xl border border-[#e6e0f5] bg-white px-4 text-sm text-[#302b42] outline-none transition placeholder:text-[#89839a] focus:border-purple-300 focus:ring-4 focus:ring-purple-100";

function toLocalInput(iso: string | undefined) {
  if (!iso) return "";
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return "";
  const pad = (value: number) => String(value).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}T${pad(date.getHours())}:${pad(date.getMinutes())}`;
}

export default function AssignmentForm() {
  const { id } = useParams();
  const navigate = useNavigate();
  const assignmentId = id ? Number(id) : null;
  const isEdit = Boolean(id);

  const [title, setTitle] = useState("");
  const [description, setDescription] = useState("");
  const [instructions, setInstructions] = useState("");
  const [courses, setCourses] = useState<Course[]>([]);
  const [batches, setBatches] = useState<Batch[]>([]);
  const [courseId, setCourseId] = useState("");
  const [batchIds, setBatchIds] = useState<number[]>([]);
  const [postingDate, setPostingDate] = useState("");
  const [dueDate, setDueDate] = useState("");
  const [maxMarks, setMaxMarks] = useState("100");
  const [status, setStatus] = useState<AssignmentStatus>("draft");
  const [attachments, setAttachments] = useState<AssignmentAttachment[]>([]);
  const [legacyLinksPending, setLegacyLinksPending] = useState(false);
  const [newFiles, setNewFiles] = useState<File[]>([]);
  const [existingStatus, setExistingStatus] = useState<AssignmentStatus>("draft");
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [formError, setFormError] = useState("");
  const statusOptions: AssignmentStatus[] =
    existingStatus === "published"
      ? ["published", "closed"]
      : existingStatus === "closed"
        ? ["closed", "published"]
        : ["draft", "published"];
  const submitLabel = !isEdit
    ? status === "draft"
      ? "Save Draft"
      : "Publish Assignment"
    : status !== existingStatus
      ? status === "closed"
        ? "Close Assignment"
        : status === "published"
          ? "Publish Assignment"
          : "Save Draft"
      : "Save Changes";

  useEffect(() => {
    Promise.all([getCourses(), getBatches()])
      .then(([courseData, batchData]) => {
        setCourses(courseData);
        setBatches(batchData);
      })
      .catch(() => setFormError("Could not load courses and batches."));
  }, []);

  useEffect(() => {
    if (!assignmentId) return;
    getAssignment(assignmentId)
      .then(({ data }) => {
        setTitle(data.title);
        setDescription(data.description);
        setInstructions(data.instructions);
        setCourseId(data.course === null ? "" : String(data.course));
        setBatchIds(data.batches);
        setPostingDate(toLocalInput(data.posting_date));
        setDueDate(toLocalInput(data.due_date));
        setMaxMarks(String(data.max_marks));
        setStatus(data.status);
        setExistingStatus(data.status);
        setAttachments(data.attachments);
        setLegacyLinksPending(data.legacy_links_pending);
      })
      .catch(() => setFormError("Assignment not found or could not be loaded."));
  }, [assignmentId]);

  const availableBatches = batches;

  const addAttachments = (event: ChangeEvent<HTMLInputElement>) => {
    const files = Array.from(event.currentTarget.files ?? []);
    setNewFiles((current) => [...current, ...files]);
    const newAttachments = files.map((file, index) => ({
      id: `${Date.now()}-${index}`,
      name: file.name,
      url: URL.createObjectURL(file),
    }));
    setAttachments((current) => [...current, ...newAttachments]);
    event.currentTarget.value = "";
  };

  const removeAttachment = (attachment: AssignmentAttachment) => {
    if (attachment.url.startsWith("blob:")) URL.revokeObjectURL(attachment.url);
    setAttachments((current) =>
      current.filter((item) => item.id !== attachment.id),
    );
    setNewFiles((current) =>
      current.filter((file) => !attachments.some((item) =>
        item.url.startsWith("blob:") && item.name === file.name,
      )),
    );
  };

  const validate = () => {
    const next: Record<string, string> = {};
    if (!title.trim()) next.title = "Enter an assignment title.";
    if (!description.trim()) next.description = "Enter a short description.";
    if (!instructions.trim()) next.instructions = "Add instructions for students.";
    if (!courseId) next.course = "Choose a course.";
    if (batchIds.length === 0) {
      next.batches = "Enter at least one batch.";
    }
    if (!postingDate) next.postingDate = "Choose when this assignment is posted.";
    if (!dueDate) next.dueDate = "Choose a submission deadline.";
    if (postingDate && dueDate && new Date(dueDate) <= new Date(postingDate)) {
      next.dueDate = "The due date must be after the posting date.";
    }

    const marks = Number(maxMarks);
    if (!Number.isInteger(marks) || marks <= 0) {
      next.maxMarks = "Maximum marks must be a whole number above 0.";
    }

    setErrors(next);
    return Object.keys(next).length === 0;
  };

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setFormError("");
    if (!validate()) return;

    try {
      const draft = {
        title: title.trim(),
        description: description.trim(),
        instructions: instructions.trim(),
        course: Number(courseId),
        batches: batchIds,
        posting_date: new Date(postingDate).toISOString(),
        due_date: new Date(dueDate).toISOString(),
        max_marks: Number(maxMarks),
        status,
        attachments,
      };
      if (assignmentId) {
        await updateAssignment(assignmentId, draft, newFiles);
      } else {
        await createAssignment(draft, newFiles);
      }
      navigate("/trainer/assignments");
    } catch (error) {
      setFormError(
        error instanceof Error ? error.message : "Could not save assignment.",
      );
    }
  };

  const error = (key: string) =>
    errors[key] ? (
      <p className="mt-1 text-sm font-medium text-red-600">{errors[key]}</p>
    ) : null;

  return (
    <>
      <Link
        to="/trainer/assignments"
        className="mb-4 inline-flex items-center gap-2 text-sm font-semibold text-purple-700 transition hover:text-purple-900"
      >
        <ArrowLeft aria-hidden="true" size={17} />
        Back to assignments
      </Link>

      <h1 className="mb-2 text-[34px] font-bold tracking-[-0.045em] text-[#19172c]">
        {isEdit ? "Edit Assignment" : "Create Assignment"}
      </h1>
      <p className="mb-6 text-sm text-[#6c6680]">
        Add the details students need, then choose when and where it is assigned.
      </p>

      {legacyLinksPending && (
        <p
          role="status"
          className="mb-4 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900"
        >
          This assignment needs a course and batch. Choose both to clear this warning.
        </p>
      )}

      <form
        onSubmit={handleSubmit}
        noValidate
        className="max-w-3xl space-y-5 rounded-2xl bg-white p-5 shadow-[0_2px_9px_rgba(65,47,105,0.07)] sm:p-7"
      >
        <div>
          <label htmlFor="assignment-title" className="text-sm font-semibold text-[#35304a]">
            Title
          </label>
          <input
            id="assignment-title"
            className={inputClass}
            placeholder="e.g. Python Loops Practice"
            value={title}
            onChange={(event) => setTitle(event.target.value)}
            aria-invalid={Boolean(errors.title)}
          />
          {error("title")}
        </div>

        <div>
          <label htmlFor="assignment-description" className="text-sm font-semibold text-[#35304a]">
            Description
          </label>
          <textarea
            id="assignment-description"
            className={`${inputClass} min-h-20 py-3`}
            placeholder="Give students a short overview"
            value={description}
            onChange={(event) => setDescription(event.target.value)}
            aria-invalid={Boolean(errors.description)}
          />
          {error("description")}
        </div>

        <div>
          <label htmlFor="assignment-instructions" className="text-sm font-semibold text-[#35304a]">
            Instructions
          </label>
          <textarea
            id="assignment-instructions"
            className={`${inputClass} min-h-32 py-3`}
            placeholder="Explain what students need to do and what to submit"
            value={instructions}
            onChange={(event) => setInstructions(event.target.value)}
            aria-invalid={Boolean(errors.instructions)}
          />
          {error("instructions")}
        </div>

        <div className="grid gap-5 sm:grid-cols-2">
          <div>
            <label htmlFor="assignment-course" className="text-sm font-semibold text-[#35304a]">
              Course
            </label>
            <select
              id="assignment-course"
              className={inputClass}
              value={courseId}
              onChange={(event) => {
                setCourseId(event.target.value);
              }}
              aria-invalid={Boolean(errors.course)}
            >
              <option value="">{isEdit ? "No course" : "Choose a course"}</option>
              {courses.map((courseOption) => (
                <option key={courseOption.id} value={courseOption.id}>
                  {courseOption.title}
                </option>
              ))}
            </select>
            {error("course")}
          </div>

          <div>
            <label htmlFor="assignment-batches" className="text-sm font-semibold text-[#35304a]">
              Assigned batches
            </label>
            <div
              id="assignment-batches"
              className="mt-1.5 space-y-2 rounded-xl border border-[#e6e0f5] bg-white p-3"
              aria-invalid={Boolean(errors.batches)}
            >
              {availableBatches.length > 0 ? (
                availableBatches.map((batch) => (
                  <label key={batch.id} className="flex items-center gap-2 text-sm text-[#302b42]">
                    <input
                      type="checkbox"
                      checked={batchIds.includes(batch.id)}
                      onChange={(event) => setBatchIds((current) =>
                        event.target.checked
                          ? [...current, batch.id]
                          : current.filter((id) => id !== batch.id),
                      )}
                    />
                    {batch.name}
                  </label>
                ))
              ) : (
                <p className="text-sm text-[#777184]">
                  "No batches are available."
                </p>
              )}
            </div>
            {error("batches")}
          </div>

          <div>
            <label htmlFor="posting-date" className="text-sm font-semibold text-[#35304a]">
              Posting date and time
            </label>
            <input
              id="posting-date"
              type="datetime-local"
              className={inputClass}
              value={postingDate}
              onChange={(event) => setPostingDate(event.target.value)}
              aria-invalid={Boolean(errors.postingDate)}
            />
            {error("postingDate")}
          </div>

          <div>
            <label htmlFor="due-date" className="text-sm font-semibold text-[#35304a]">
              Submission due date and time
            </label>
            <input
              id="due-date"
              type="datetime-local"
              className={inputClass}
              value={dueDate}
              onChange={(event) => setDueDate(event.target.value)}
              aria-invalid={Boolean(errors.dueDate)}
            />
            {error("dueDate")}
          </div>

          <div>
            <label htmlFor="max-marks" className="text-sm font-semibold text-[#35304a]">
              Maximum marks
            </label>
            <input
              id="max-marks"
              type="number"
              min={1}
              step={1}
              className={inputClass}
              value={maxMarks}
              onChange={(event) => setMaxMarks(event.target.value)}
              aria-invalid={Boolean(errors.maxMarks)}
            />
            {error("maxMarks")}
          </div>

          <div>
            <label htmlFor="assignment-status" className="text-sm font-semibold text-[#35304a]">
              Status
            </label>
            <select
              id="assignment-status"
              className={inputClass}
              value={status}
              onChange={(event) =>
                setStatus(event.target.value as AssignmentStatus)
              }
            >
              {statusOptions.map((option) => (
                <option key={option} value={option}>
                  {option[0].toUpperCase() + option.slice(1)}
                </option>
              ))}
            </select>
            <p className="mt-1 text-xs text-[#777184]">
              {status === "draft"
                ? "Drafts are hidden from students."
                : status === "published"
                  ? "Published assignments are visible to the selected batches."
                  : "Closed assignments are hidden from students and cannot accept submissions."}
            </p>
          </div>
        </div>

        <div>
          <p className="text-sm font-semibold text-[#35304a]">
            Attachments (optional)
          </p>
          <label className="mt-1.5 inline-flex h-11 cursor-pointer items-center gap-2 rounded-xl border border-[#e5def8] bg-white px-4 text-sm font-semibold text-purple-700 transition hover:bg-purple-50">
            <Paperclip aria-hidden="true" size={17} />
            Add files
            <input
              type="file"
              multiple
              className="sr-only"
              onChange={addAttachments}
            />
          </label>
          {attachments.length > 0 ? (
            <ul className="mt-3 space-y-2">
              {attachments.map((attachment) => (
                <li
                  key={attachment.id}
                  className="flex items-center justify-between gap-3 rounded-lg bg-[#f8f6fc] px-3 py-2 text-sm"
                >
                  <a
                    href={attachment.url}
                    download={attachment.name}
                    className="truncate font-medium text-purple-700 hover:underline"
                  >
                    {attachment.name}
                  </a>
                  <button
                    type="button"
                    onClick={() => removeAttachment(attachment)}
                    aria-label={`Remove ${attachment.name}`}
                    className="rounded p-1 text-[#777184] hover:bg-white hover:text-red-600"
                  >
                    <X aria-hidden="true" size={16} />
                  </button>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-[#777184]">No files attached.</p>
          )}
          <p className="mt-2 text-xs text-[#777184]">
            Files are held in this browser session only; they are not uploaded to a server.
          </p>
        </div>

        {formError && (
          <p role="alert" className="text-sm font-medium text-red-600">
            {formError}
          </p>
        )}

        <div className="flex flex-wrap gap-3 border-t border-[#f0edf5] pt-5">
          <button
            type="submit"
            className="inline-flex h-11 items-center rounded-xl bg-purple-600 px-5 text-sm font-semibold text-white transition hover:bg-purple-700 focus:outline-none focus:ring-4 focus:ring-purple-200"
          >
            {submitLabel}
          </button>
          <Link
            to="/trainer/assignments"
            className="inline-flex h-11 items-center rounded-xl border border-[#e5def8] bg-white px-5 text-sm font-semibold text-[#35304a] transition hover:bg-purple-50"
          >
            Cancel
          </Link>
        </div>
      </form>
    </>
  );
}
