import { beforeEach, describe, expect, it, vi } from "vitest";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { BrowserRouter } from "react-router-dom";
import AttendancePage from "./AttendancePage";

const mocks = vi.hoisted(() => ({
  summary: vi.fn(),
  me: vi.fn(),
  calendar: vi.fn(),
  courses: vi.fn(),
  recent: vi.fn(),
  sessions: vi.fn(),
  monthlyReport: vi.fn(),
  export: vi.fn(),
  login: vi.fn(),
}));

vi.mock("../../../auth/useAuth", () => ({
  useAuth: () => ({ login: mocks.login }),
}));

vi.mock("./api", () => ({
  attendanceApi: {
    summary: mocks.summary, me: mocks.me, calendar: mocks.calendar, courses: mocks.courses,
    recent: mocks.recent, sessions: mocks.sessions, monthlyReport: mocks.monthlyReport,
    export: mocks.export,
  },
  ApiError: class ApiError extends Error {
    readonly status: number;

    constructor(message: string, status: number) {
      super(message);
      this.status = status;
    }
  },
}));

describe("AttendancePage", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mocks.summary.mockResolvedValue({
      total_classes: 2,
      classes_attended: 1,
      present_count: 1,
      late_count: 0,
      absent_count: 1,
      attendance_percentage: 50,
    });
    mocks.me.mockResolvedValue({ name: "Test Student", student_number: "S-100" });
    mocks.calendar.mockResolvedValue({
      year: 2026,
      month: 11,
      days: [{ date: "2026-11-02", status: "present" }],
    });
    mocks.courses.mockResolvedValue({
      count: 1,
      next: null,
      previous: null,
      results: [{
        id: 1, name: "Python for Data Analysis", code: "PY101",
        total_classes: 2, present_count: 1, late_count: 0, absent_count: 1,
        attendance_percentage: 50,
      }],
    });
    mocks.recent.mockResolvedValue([]);
    mocks.sessions.mockResolvedValue({ results: [], count: 0, next: null, previous: null });
    mocks.monthlyReport.mockResolvedValue({
      year: 2026, month: 11, total_classes: 2,
      present_count: 1, late_count: 0, absent_count: 1, attendance_percentage: 50,
      previous_month: { year: 2026, month: 10, total_classes: 0, attendance_percentage: 0 },
    });
  });

  it("renders API values and requests session data when its tab is opened", async () => {
    render(<BrowserRouter><AttendancePage /></BrowserRouter>);
    expect(await screen.findByText("Python for Data Analysis")).toBeInTheDocument();
    expect(screen.getAllByText("50%")).toHaveLength(2);
    fireEvent.click(screen.getByRole("tab", { name: "Session-wise" }));
    await waitFor(() => expect(mocks.sessions).toHaveBeenCalled());
    expect(await screen.findByText("Session-wise Attendance")).toBeInTheDocument();
  });

  it("offers a retry when the API fails", async () => {
    mocks.summary.mockRejectedValueOnce(new Error("Service unavailable"));
    render(<BrowserRouter><AttendancePage /></BrowserRouter>);
    expect(await screen.findByText("Service unavailable")).toBeInTheDocument();
    fireEvent.click(screen.getByRole("button", { name: /retry/i }));
    expect(await screen.findByText("Python for Data Analysis")).toBeInTheDocument();
  });

  it("shows the shared login form on 401 and signs in with useAuth", async () => {
    const { ApiError } = await import("./api");
    mocks.summary.mockRejectedValueOnce(new ApiError("Not signed in", 401));
    mocks.login.mockResolvedValue(undefined);
    render(<BrowserRouter><AttendancePage /></BrowserRouter>);
    expect(await screen.findByText("Sign in to view attendance")).toBeInTheDocument();
    fireEvent.change(screen.getByLabelText("Username"), { target: { value: "student1" } });
    fireEvent.change(screen.getByLabelText("Password"), { target: { value: "secret-pass" } });
    fireEvent.click(screen.getByRole("button", { name: "Sign in" }));
    await waitFor(() => expect(mocks.login).toHaveBeenCalledWith("student1", "secret-pass"));
    expect(await screen.findByText("Python for Data Analysis")).toBeInTheDocument();
  });
});
