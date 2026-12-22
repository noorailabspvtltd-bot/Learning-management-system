// @vitest-environment jsdom

import "@testing-library/jest-dom/vitest";
import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { MemoryRouter } from "react-router-dom";
import { getAssignments } from "../../api/assignmentApi";
import type { Assignment } from "../../types/assignment";
import AssignmentList from "./AssignmentList";

vi.mock("../../api/assignmentApi", () => ({
  closeAssignment: vi.fn(),
  deleteAssignment: vi.fn(),
  getAssignments: vi.fn(),
}));

const mockGetAssignments = vi.mocked(getAssignments);

const unlinkedAssignment: Assignment = {
  id: 2,
  title: "Legacy assignment",
  description: "Preserved legacy record",
  instructions: "Update its course and batch.",
  course: null,
  course_name: null,
  batches: [],
  batch_names: [],
  posting_date: "2026-12-01T10:00:00Z",
  due_date: "2027-01-01T10:00:00Z",
  max_marks: 50,
  status: "draft",
  attachments: [],
  total_students: 0,
  legacy_links_pending: true,
  submissions: [],
};

describe("AssignmentList", () => {
  afterEach(cleanup);

  beforeEach(() => {
    vi.clearAllMocks();
    mockGetAssignments.mockResolvedValue({
      data: {
        count: 1,
        next: null,
        previous: null,
        results: [unlinkedAssignment],
      },
    } as Awaited<ReturnType<typeof getAssignments>>);
  });

  it("shows unlinked legacy assignments without crashing", async () => {
    render(
      <MemoryRouter initialEntries={["/trainer/assignments"]}>
        <AssignmentList />
      </MemoryRouter>,
    );

    expect(await screen.findByText("No course")).toBeInTheDocument();
    expect(screen.getByText("No batches")).toBeInTheDocument();
    expect(screen.getByText("Needs links")).toBeInTheDocument();
    expect(
      screen.getByRole("link", { name: "Edit Legacy assignment" }),
    ).toHaveAttribute("href", "/trainer/assignments/2/edit");
  });
});
