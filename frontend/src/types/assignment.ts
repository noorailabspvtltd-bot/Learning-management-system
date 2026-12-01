export type AssignmentStatus = "draft" | "published" | "closed";
export type SubmissionStatus = "submitted" | "graded";

export interface AssignmentAttachment {
  id: string;
  name: string;
  url: string;
}

export interface AssignmentSubmission {
  id: number;
  studentId: number;
  studentName: string;
  batch: string;
  fileName: string;
  fileUrl: string;
  submittedAt: string;
  status: SubmissionStatus;
  marks: number | null;
  feedback: string;
}

export interface Assignment {
  id: number;
  title: string;
  description: string;
  instructions: string;
  course: string;
  batches: string[];
  posting_date: string;
  due_date: string;
  max_marks: number;
  status: AssignmentStatus;
  attachments: AssignmentAttachment[];
  total_students: number;
  submissions: AssignmentSubmission[];
}

export type AssignmentDraft = Omit<
  Assignment,
  "id" | "total_students" | "submissions"
>;

export interface MockStudent {
  id: number;
  name: string;
  batch: string;
}
