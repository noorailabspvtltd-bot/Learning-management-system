// @vitest-environment jsdom

import "@testing-library/jest-dom/vitest";
import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { getStudents } from "../../api/studentApi";
import type { Paginated, Student } from "../../types/student";
import StudentList from "./StudentList";

vi.mock("../../api/studentApi", () => ({
  getStudents: vi.fn(),
}));

const mockGetStudents = vi.mocked(getStudents);

const studentA: Student = {
  id: 1,
  first_name: "Aditi",
  last_name: "Kumar",
  email: "aditi@example.com",
  phone: "1234567890",
  date_of_birth: null,
  gender: "female",
  address: "",
  is_active: true,
  batches: [],
  batch_names: [],
};

const studentB: Student = {
  ...studentA,
  id: 2,
  first_name: "Rahul",
  last_name: "Sharma",
  email: "rahul@example.com",
  is_active: false,
};

function response(results: Student[], next: string | null = null) {
  return {
    data: { count: results.length, next, previous: null, results } satisfies Paginated<Student>,
  } as Awaited<ReturnType<typeof getStudents>>;
}

function renderStudentList() {
  return render(
    <MemoryRouter initialEntries={["/admin/students"]}>
      <StudentList />
    </MemoryRouter>,
  );
}

describe("StudentList", () => {
  afterEach(() => {
    cleanup();
    vi.unstubAllGlobals();
  });

  beforeEach(() => {
    vi.clearAllMocks();
    mockGetStudents.mockResolvedValue(response([studentA]));
  });

  it("shows a loading message while students are being fetched", () => {
    mockGetStudents.mockReturnValue(new Promise(() => {}) as ReturnType<typeof getStudents>);

    renderStudentList();

    expect(screen.getByText("Loading students…")).toBeInTheDocument();
  });

  it("renders student details and does not show a delete action", async () => {
    mockGetStudents.mockResolvedValue(response([studentA, studentB]));

    renderStudentList();

    expect(await screen.findByText("Aditi Kumar")).toBeInTheDocument();
    expect(screen.getByText("aditi@example.com")).toBeInTheDocument();
    expect(screen.getByText("Active")).toBeInTheDocument();
    expect(screen.getByText("Inactive")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /delete/i })).not.toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Add Student" })).toHaveAttribute("href", "/admin/students/new");
  });

  it("shows an empty result for an unmatched search and lets the trainer clear it", async () => {
    const user = userEvent.setup();
    mockGetStudents.mockImplementation(async (page = 1, search = "") => {
      void page;
      return response(search ? [] : [studentA]);
    });

    renderStudentList();
    expect(await screen.findByText("Aditi Kumar")).toBeInTheDocument();

    await user.type(screen.getByPlaceholderText("Search by name or email..."), "abcd");
    expect(await screen.findByText(/No students found for “abcd”/)).toBeInTheDocument();
    expect(mockGetStudents).toHaveBeenLastCalledWith(1, "abcd");

    await user.click(screen.getByRole("button", { name: "Clear search" }));
    expect(await screen.findByText("Aditi Kumar")).toBeInTheDocument();
  });

  it("shows an error instead of loading forever when the API request fails", async () => {
    mockGetStudents.mockRejectedValue(new Error("Network unavailable"));

    renderStudentList();

    expect(await screen.findByText(/Could not load students/)).toBeInTheDocument();
    expect(screen.queryByText("Loading students…")).not.toBeInTheDocument();
  });

  it("loads the next page and disables Previous on the first page", async () => {
    const user = userEvent.setup();
    mockGetStudents.mockImplementation(async (page = 1) =>
      page === 1 ? response([studentA], "next-page") : response([studentB]),
    );

    renderStudentList();
    expect(await screen.findByText("Aditi Kumar")).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Prev" })).toBeDisabled();

    await user.click(screen.getByRole("button", { name: "Next" }));
    expect(await screen.findByText("Rahul Sharma")).toBeInTheDocument();
    expect(mockGetStudents).toHaveBeenLastCalledWith(2, "");
  });

  it("exports all pages of students to a CSV", async () => {
    const user = userEvent.setup();
    const createObjectURL = vi.fn().mockReturnValue("blob:students");
    const revokeObjectURL = vi.fn();
    vi.stubGlobal("URL", { createObjectURL, revokeObjectURL });
    const click = vi.spyOn(HTMLAnchorElement.prototype, "click").mockImplementation(() => {});
    mockGetStudents.mockImplementation(async (page = 1) =>
      page === 1 ? response([studentA], "next-page") : response([studentB]),
    );

    renderStudentList();
    await screen.findByText("Aditi Kumar");
    await user.click(screen.getByRole("button", { name: "Export" }));

    await waitFor(() => expect(createObjectURL).toHaveBeenCalledOnce());
    expect(mockGetStudents).toHaveBeenCalledWith(2, "");
    expect(click).toHaveBeenCalledOnce();

    click.mockRestore();
    vi.unstubAllGlobals();
  });
});
