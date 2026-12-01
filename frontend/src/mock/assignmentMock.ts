import type {
  Assignment,
  AssignmentDraft,
  AssignmentSubmission,
  MockStudent,
} from "../types/assignment";

export const mockCourses = ["Python Fundamentals", "Web Development"];

export const mockBatches = [
  "Python Batch A",
  "Python Batch B",
  "Web Development Batch",
];

export const mockStudents: MockStudent[] = [
  { id: 101, name: "Aarav Sharma", batch: "Python Batch A" },
  { id: 102, name: "Mia Patel", batch: "Python Batch A" },
  { id: 103, name: "Noah Khan", batch: "Python Batch B" },
  { id: 104, name: "Sara Ahmed", batch: "Python Batch B" },
  { id: 105, name: "Ishaan Rao", batch: "Web Development Batch" },
  { id: 106, name: "Zoya Ali", batch: "Web Development Batch" },
];

const sampleFile = (name: string) =>
  `data:text/plain;charset=utf-8,${encodeURIComponent(`Sample file: ${name}`)}`;

export const mockAssignments: Assignment[] = [
  {
    id: 1,
    title: "Python Loops Practice",
    description: "Practice iteration and problem-solving with Python.",
    instructions: "Write five programs using for and while loops. Include a short explanation for each program.",
    course: "Python Fundamentals",
    batches: ["Python Batch A", "Python Batch B"],
    posting_date: "2026-11-25T09:00:00.000Z",
    due_date: "2026-12-05T17:00:00.000Z",
    max_marks: 50,
    status: "published",
    attachments: [
      {
        id: "assignment-1-brief",
        name: "loops-practice-brief.txt",
        url: sampleFile("loops-practice-brief.txt"),
      },
    ],
    total_students: 30,
    submissions: [
      {
        id: 1,
        studentId: 101,
        studentName: "Aarav Sharma",
        batch: "Python Batch A",
        fileName: "aarav-loops.txt",
        fileUrl: sampleFile("aarav-loops.txt"),
        submittedAt: "2026-11-29T11:30:00.000Z",
        status: "graded",
        marks: 44,
        feedback: "Clear solutions. Add comments to explain the edge cases.",
      },
      {
        id: 2,
        studentId: 103,
        studentName: "Noah Khan",
        batch: "Python Batch B",
        fileName: "noah-loops.txt",
        fileUrl: sampleFile("noah-loops.txt"),
        submittedAt: "2026-12-01T08:15:00.000Z",
        status: "submitted",
        marks: null,
        feedback: "",
      },
    ],
  },
  {
    id: 2,
    title: "Functions and Modules",
    description: "Organize reusable Python code.",
    instructions: "Create a module with three reusable functions and include a small test for each one.",
    course: "Python Fundamentals",
    batches: ["Python Batch B"],
    posting_date: "2026-11-10T09:00:00.000Z",
    due_date: "2026-12-12T17:00:00.000Z",
    max_marks: 100,
    status: "published",
    attachments: [],
    total_students: 14,
    submissions: [
      {
        id: 3,
        studentId: 104,
        studentName: "Sara Ahmed",
        batch: "Python Batch B",
        fileName: "sara-functions.txt",
        fileUrl: sampleFile("sara-functions.txt"),
        submittedAt: "2026-11-30T14:00:00.000Z",
        status: "graded",
        marks: 88,
        feedback: "Good structure and useful tests. Consider adding type hints.",
      },
    ],
  },
  {
    id: 3,
    title: "Build a Landing Page",
    description: "Build a responsive landing page with HTML and CSS.",
    instructions: "Submit your HTML and CSS files and include screenshots at mobile and desktop widths.",
    course: "Web Development",
    batches: ["Web Development Batch"],
    posting_date: "2026-12-02T09:00:00.000Z",
    due_date: "2026-12-10T17:00:00.000Z",
    max_marks: 75,
    status: "draft",
    attachments: [],
    total_students: 24,
    submissions: [],
  },
];

export function saveMockAssignment(
  id: number | null,
  draft: AssignmentDraft,
): Assignment {
  const totalStudents = mockStudents.filter((student) =>
    draft.batches.includes(student.batch),
  ).length;

  if (id !== null) {
    const existing = mockAssignments.find((assignment) => assignment.id === id);
    if (!existing) throw new Error("Assignment not found.");

    Object.assign(existing, draft, { total_students: totalStudents });
    return existing;
  }

  const nextId = Math.max(0, ...mockAssignments.map((assignment) => assignment.id)) + 1;
  const created: Assignment = {
    ...draft,
    id: nextId,
    total_students: totalStudents,
    submissions: [],
  };
  mockAssignments.unshift(created);
  return created;
}

export function deleteMockAssignment(id: number) {
  const index = mockAssignments.findIndex((assignment) => assignment.id === id);
  if (index >= 0) mockAssignments.splice(index, 1);
}

export function closeMockAssignment(id: number) {
  const assignment = mockAssignments.find((item) => item.id === id);
  if (!assignment) throw new Error("Assignment not found.");
  if (assignment.status !== "published") {
    throw new Error("Only published assignments can be closed.");
  }

  assignment.status = "closed";
}

export function submitMockAssignment(
  assignmentId: number,
  student: MockStudent,
  file: File,
): AssignmentSubmission {
  const assignment = mockAssignments.find((item) => item.id === assignmentId);
  if (!assignment) throw new Error("Assignment not found.");
  if (!assignment.batches.includes(student.batch)) {
    throw new Error("This assignment is not assigned to the selected student's batch.");
  }
  if (assignment.status !== "published") {
    throw new Error("This assignment is not open for submissions.");
  }
  if (Date.now() > new Date(assignment.due_date).getTime()) {
    throw new Error("The submission deadline has passed.");
  }

  const submission: AssignmentSubmission = {
    id:
      assignment.submissions.find((item) => item.studentId === student.id)?.id ??
      Math.max(0, ...assignment.submissions.map((item) => item.id)) + 1,
    studentId: student.id,
    studentName: student.name,
    batch: student.batch,
    fileName: file.name,
    fileUrl: URL.createObjectURL(file),
    submittedAt: new Date().toISOString(),
    status: "submitted",
    marks: null,
    feedback: "",
  };
  const existingIndex = assignment.submissions.findIndex(
    (item) => item.studentId === student.id,
  );
  if (existingIndex >= 0) {
    assignment.submissions[existingIndex] = submission;
  } else {
    assignment.submissions.push(submission);
  }

  return submission;
}

export function gradeMockSubmission(
  assignmentId: number,
  submissionId: number,
  marks: number,
  feedback: string,
) {
  const assignment = mockAssignments.find((item) => item.id === assignmentId);
  if (!assignment) throw new Error("Assignment not found.");

  const submission = assignment.submissions.find((item) => item.id === submissionId);
  if (!submission) throw new Error("Submission not found.");
  if (!Number.isFinite(marks) || marks < 0 || marks > assignment.max_marks) {
    throw new Error(`Marks must be between 0 and ${assignment.max_marks}.`);
  }

  submission.marks = marks;
  submission.feedback = feedback.trim();
  submission.status = "graded";
}
