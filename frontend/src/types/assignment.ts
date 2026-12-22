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
  course: number | null;
  course_name: string | null;
  batches: number[];
  batch_names: string[];
  posting_date: string;
  due_date: string;
  max_marks: number;
  status: AssignmentStatus;
  attachments: AssignmentAttachment[];
  total_students: number;
  legacy_links_pending: boolean;
  submissions: AssignmentSubmission[];
}

export type AssignmentDraft = Omit<
  Assignment,
  | "id"
  | "course_name"
  | "batch_names"
  | "total_students"
  | "legacy_links_pending"
  | "submissions"
>;

export interface MockStudent {
  id: number;
  name: string;
  batch: string;
}
