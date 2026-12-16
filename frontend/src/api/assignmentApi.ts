import axios from "axios";
import type { Assignment, AssignmentDraft } from "../types/assignment";
import type { Paginated } from "../types/student";

const api = axios.create({
  baseURL: import.meta.env.VITE_API_URL ?? "http://127.0.0.1:8000/api",
});

export const getAssignments = () =>
  api.get<Paginated<Assignment>>("/assignments/");

export const getAssignment = (id: number) =>
  api.get<Assignment>(`/assignments/${id}/`);

export const createAssignment = (draft: AssignmentDraft, files: File[]) => {
  const formData = toFormData(draft);
  files.forEach((file) => formData.append("attachments", file));
  return api.post<Assignment>("/assignments/", formData);
};

export const updateAssignment = (
  id: number,
  draft: AssignmentDraft,
  files: File[],
) => {
  const formData = toFormData(draft);
  files.forEach((file) => formData.append("attachments", file));
  return api.patch<Assignment>(`/assignments/${id}/`, formData);
};

export const deleteAssignment = (id: number) =>
  api.delete(`/assignments/${id}/`);

export const closeAssignment = (id: number) =>
  api.post<Assignment>(`/assignments/${id}/close/`);

export const submitAssignment = (
  assignmentId: number,
  studentId: number,
  file: File,
) => {
  const formData = new FormData();
  formData.append("student", String(studentId));
  formData.append("file", file);
  return api.post(
    `/assignments/${assignmentId}/submissions/`,
    formData,
  );
};

export const gradeSubmission = (
  assignmentId: number,
  submissionId: number,
  marks: number,
  feedback: string,
) =>
  api.patch(
    `/assignments/${assignmentId}/submissions/${submissionId}/grade/`,
    { marks, feedback },
  );

function toFormData(draft: AssignmentDraft) {
  const formData = new FormData();
  Object.entries(draft).forEach(([key, value]) => {
    if (key === "attachments") return;
    if (Array.isArray(value)) {
      formData.append(key, JSON.stringify(value));
    } else if (value !== undefined && value !== null) {
      formData.append(key, String(value));
    }
  });
  return formData;
}
