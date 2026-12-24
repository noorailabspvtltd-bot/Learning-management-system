import { cleanup, render, screen } from "@testing-library/react";
import type { AxiosAdapter } from "axios";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { client } from "../../api/client";
import { tokenStorage } from "../../auth/tokenStorage";
import Attendance from "./Attendance";

// A small fake backend: the access token is the username, and each trainer has their own batches.
const BATCHES: Record<string, string[]> = {
  trainer1: ["Python Demo Batch"],
  trainer2: ["Web Demo Batch"],
  trainer3: [],
};

const fakeBackend: AxiosAdapter = async (config) => {
  const username = String(config.headers.Authorization).replace("Bearer ", "");
  const data = config.url === "/batches/"
    ? { count: 1, next: null, previous: null, results: BATCHES[username].map((name, id) => ({ id, name })) }
    : config.url === "/attendance/dashboard"
      ? { average_attendance: 0, trend: null, total_students: 0, present_students: 0, absent_students: 0 }
      : [];
  return { data, status: 200, statusText: "OK", headers: {}, config };
};

function openAs(username: string) {
  tokenStorage.setTokens(username, "refresh");
  render(<Attendance />);
}

describe("trainer Attendance page", () => {
  const originalAdapter = client.defaults.adapter;

  beforeEach(() => {
    localStorage.clear();
    client.defaults.adapter = fakeBackend;
  });

  afterEach(() => {
    cleanup();
    client.defaults.adapter = originalAdapter;
  });

  it("does not show the previous trainer's batches after another trainer logs in", async () => {
    openAs("trainer1");
    expect(await screen.findByRole("option", { name: "Python Demo Batch" })).toBeInTheDocument();

    cleanup();
    openAs("trainer2");
    expect(await screen.findByRole("option", { name: "Web Demo Batch" })).toBeInTheDocument();
    expect(screen.queryByRole("option", { name: "Python Demo Batch" })).not.toBeInTheDocument();
  });

  it("tells a trainer without batches that none are assigned", async () => {
    openAs("trainer3");

    expect(await screen.findByText("No batches assigned to you.")).toBeInTheDocument();
    expect(screen.queryByRole("button", { name: /export/i })).not.toBeInTheDocument();
  });
});
