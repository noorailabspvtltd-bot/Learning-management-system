import { cleanup, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import type { ComponentType } from "react";
import { MemoryRouter } from "react-router-dom";
import { afterEach, describe, expect, it, vi } from "vitest";
import { AuthContext } from "../auth/context";
import type { AuthContextValue, Role } from "../auth/types";
import AdminLayout from "./AdminLayout";
import StudentLayout from "./StudentLayout";
import TrainerLayout from "./TrainerLayout";

function renderLayout(Layout: ComponentType, role: Role, logout = vi.fn()) {
  const auth: AuthContextValue = {
    user: { id: 1, username: `${role.toLowerCase()}1`, role, student_id: null, trainer_id: null },
    role,
    loading: false,
    login: vi.fn(),
    logout,
  };
  render(
    <AuthContext.Provider value={auth}>
      <MemoryRouter>
        <Layout />
      </MemoryRouter>
    </AuthContext.Provider>,
  );
  return within(screen.getByRole("navigation"));
}

function menuLinks(nav: ReturnType<typeof renderLayout>) {
  return nav.getAllByRole("link").map((link: HTMLElement) => [link.textContent, link.getAttribute("href")]);
}

const DEAD_LINKS = ["Live Classes", "Reports", "Resources", "Announcements"];

describe("portal layouts", () => {
  afterEach(cleanup);

  it("Admin layout shows the admin menu", () => {
    const nav = renderLayout(AdminLayout, "ADMIN");
    expect(menuLinks(nav)).toEqual([
      ["Dashboard", "/admin"],
      ["Students", "/admin/students"],
      ["Trainers", "/admin/trainers"],
      ["Batches", "/admin/batches"],
      ["Courses", "/admin/courses"],
    ]);
  });

  it("Trainer layout shows the trainer menu", () => {
    const nav = renderLayout(TrainerLayout, "TRAINER");
    expect(menuLinks(nav)).toEqual([
      ["Dashboard", "/trainer"],
      ["My Batches", "/trainer/batches"],
      ["Attendance", "/trainer/attendance"],
      ["Assignments", "/trainer/assignments"],
      ["Assessments", "/trainer/assessments"],
      ["Courses", "/trainer/courses"],
    ]);
  });

  it("Student layout shows the student menu", () => {
    const nav = renderLayout(StudentLayout, "STUDENT");
    expect(menuLinks(nav)).toEqual([
      ["Dashboard", "/student"],
      ["My Courses", "/student/courses"],
      ["My Assignments", "/student/assignments"],
      ["My Attendance", "/student/attendance"],
    ]);
  });

  it.each([
    ["Admin", AdminLayout, "ADMIN"],
    ["Trainer", TrainerLayout, "TRAINER"],
    ["Student", StudentLayout, "STUDENT"],
  ] as const)("%s layout has no dead links", (_name, Layout, role) => {
    renderLayout(Layout, role);
    for (const label of DEAD_LINKS) {
      expect(screen.queryByText(label)).not.toBeInTheDocument();
    }
  });

  it("header shows the user's name and role, and Logout calls logout()", async () => {
    const logout = vi.fn();
    renderLayout(TrainerLayout, "TRAINER", logout);

    const header = within(screen.getByRole("banner"));
    expect(header.getByText("trainer1")).toBeInTheDocument();
    expect(header.getByText("Trainer")).toBeInTheDocument();

    await userEvent.click(header.getByRole("button", { name: /logout/i }));
    expect(logout).toHaveBeenCalledOnce();
  });
});
