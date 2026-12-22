import client from "./client";
import type { Assignment, AssignmentDraft } from "../types/assignment";
import type { Paginated } from "../types/student";

export const getAssignments = () =>
  client.get<Paginated<Assignment>>("/assignments/");

export const getAssignment = (id: number) =>
  client.get<Assignment>(`/assignments/${id}/`);

export const createAssignment = (draft: AssignmentDraft, files: File[]) => {
  const formData = toFormData(draft);
  files.forEach((file) => formData.append("attachments", file));
  return client.post<Assignment>("/assignments/", formData);
};

export const updateAssignment = (
  id: number,
  draft: AssignmentDraft,
  files: File[],
) => {
  const formData = toFormData(draft);
  files.forEach((file) => formData.append("attachments", file));
  return client.patch<Assignment>(`/assignments/${id}/`, formData);
};

export const deleteAssignment = (id: number) =>
  client.delete(`/assignments/${id}/`);

export const closeAssignment = (id: number) =>
  client.post<Assignment>(`/assignments/${id}/close/`);

export const submitAssignment = (
  assignmentId: number,
  studentId: number,
  file: File,
) => {
  const formData = new FormData();
  formData.append("student", String(studentId));
  formData.append("file", file);
  return client.post(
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
  client.patch(
    `/assignments/${assignmentId}/submissions/${submissionId}/grade/`,
    { marks, feedback },
  );

function toFormData(draft: AssignmentDraft) {
  const formData = new FormData();
  Object.entries(draft).forEach(([key, value]) => {
    if (key === "attachments") return;
    if (Array.isArray(value)) {
      if (key === "batches") {
        value.forEach((batchId) => formData.append(key, String(batchId)));
      } else {
        formData.append(key, JSON.stringify(value));
      }
    } else if (value !== undefined && value !== null) {
      formData.append(key, String(value));
    }
  });
  return formData;
}
