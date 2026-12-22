import { cleanup, render, screen } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import App from "./App";

// Uses the TEMP dev role from AuthContext to pick the logged-in portal.
function renderAt(path: string, role: string) {
  vi.stubEnv("VITE_DEV_ROLE", role);
  window.history.pushState({}, "", path);
  return render(<App />);
}

describe("App routes", () => {
  beforeEach(() => localStorage.clear());

  afterEach(() => {
    cleanup();
    vi.unstubAllEnvs();
  });

  it.each([
    ["ADMIN", "/admin", "Admin portal"],
    ["TRAINER", "/trainer", "Trainer portal"],
    ["STUDENT", "/student", "Student portal"],
  ])("/ sends a %s user to %s", async (role, path, portalText) => {
    renderAt("/", role);

    expect(await screen.findByText(new RegExp(portalText))).toBeInTheDocument();
    expect(window.location.pathname).toBe(path);
  });

  it("shows a 404 page for unknown paths", async () => {
    renderAt("/does-not-exist", "ADMIN");

    expect(await screen.findByText("Page not found")).toBeInTheDocument();
  });
});
