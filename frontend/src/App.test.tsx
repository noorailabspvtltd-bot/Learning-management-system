import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { AxiosError, type AxiosAdapter, type InternalAxiosRequestConfig } from "axios";
import { afterEach, beforeEach, describe, expect, it } from "vitest";
import { client } from "./api/client";
import App from "./App";
import { tokenStorage } from "./auth/tokenStorage";

// A small fake backend: the username decides the role, and the access token is the username.
const ROLES: Record<string, string | null> = {
  admin1: "ADMIN",
  trainer1: "TRAINER",
  student1: "STUDENT",
  norole: null,
};
const PASSWORD = "test-pass";

function reply(config: InternalAxiosRequestConfig, status: number, data: unknown) {
  const response = { data, status, statusText: "", headers: {}, config };
  if (status >= 400) throw new AxiosError("Request failed", "ERR_BAD_REQUEST", config, null, response);
  return response;
}

const fakeBackend: AxiosAdapter = async (config) => {
  if (config.url === "/auth/token/") {
    const { username, password } = JSON.parse(config.data as string);
    if (!(username in ROLES) || password !== PASSWORD) {
      return reply(config, 401, { detail: "No active account found with the given credentials" });
    }
    return reply(config, 200, { access: username, refresh: "refresh" });
  }
  if (config.url === "/auth/me/") {
    const username = String(config.headers.Authorization).replace("Bearer ", "");
    if (!(username in ROLES)) return reply(config, 401, {});
    return reply(config, 200, { id: 1, username, role: ROLES[username], student_id: null, trainer_id: null });
  }
  if (config.url === "/auth/token/refresh/") return reply(config, 401, {});
  return reply(config, 200, []); // Lists on the portal pages.
};

function renderAt(path: string, loggedInAs?: string) {
  if (loggedInAs) tokenStorage.setTokens(loggedInAs, "refresh");
  window.history.pushState(null, "", path);
  render(<App />);
}

async function signIn(username: string, password = PASSWORD) {
  await userEvent.type(await screen.findByLabelText("Username"), username);
  await userEvent.type(screen.getByLabelText("Password"), password);
  await userEvent.click(screen.getByRole("button", { name: "Sign in" }));
}

const expectPath = (path: string) => waitFor(() => expect(window.location.pathname).toBe(path));

const PORTALS = [
  ["admin1", "/admin", "Admin navigation"],
  ["trainer1", "/trainer", "Trainer navigation"],
  ["student1", "/student", "Student navigation"],
] as const;

describe("App login and routes", () => {
  const originalAdapter = client.defaults.adapter;

  beforeEach(() => {
    localStorage.clear();
    client.defaults.adapter = fakeBackend;
  });

  afterEach(() => {
    cleanup();
    client.defaults.adapter = originalAdapter;
  });

  it.each(PORTALS)("%s signs in and lands on %s", async (username, home, navigation) => {
    renderAt("/login");
    await signIn(username);

    expect(await screen.findByRole("navigation", { name: navigation })).toBeInTheDocument();
    await expectPath(home);
  });

  it.each(PORTALS)("%s is sent from / and /login to %s when already logged in", async (username, home, navigation) => {
    renderAt("/", username);
    expect(await screen.findByRole("navigation", { name: navigation })).toBeInTheDocument();
    await expectPath(home);

    cleanup();
    renderAt("/login", username);
    expect(await screen.findByRole("navigation", { name: navigation })).toBeInTheDocument();
    await expectPath(home);
  });

  it.each([
    ["student1", "/admin", "/student"],
    ["student1", "/trainer/batches", "/student"],
    ["trainer1", "/admin/students", "/trainer"],
    ["admin1", "/student", "/admin"],
  ])("%s opening %s is sent to %s", async (username, wanted, home) => {
    renderAt(wanted, username);

    await screen.findByRole("navigation");
    await expectPath(home);
  });

  it.each(["/", "/admin", "/trainer", "/student"])("%s sends a logged-out visitor to /login", async (path) => {
    renderAt(path);

    expect(await screen.findByRole("button", { name: "Sign in" })).toBeInTheDocument();
    await expectPath("/login");
  });

  it("returns to the wanted page, with its query, after login", async () => {
    renderAt("/admin/trainers?page=2");
    await expectPath("/login");
    await signIn("admin1");

    await expectPath("/admin/trainers");
    expect(window.location.search).toBe("?page=2");
  });

  it("does not return to a page of another role after login", async () => {
    renderAt("/admin");
    await signIn("student1");

    await expectPath("/student");
  });

  it("logout goes to /login and closes the portal", async () => {
    renderAt("/trainer", "trainer1");
    await userEvent.click(await screen.findByRole("button", { name: /logout/i }));

    expect(await screen.findByRole("button", { name: "Sign in" })).toBeInTheDocument();
    await expectPath("/login");
    expect(tokenStorage.getAccess()).toBeNull();
  });

  it("an expired session goes to /login", async () => {
    renderAt("/student", "expired-token");

    expect(await screen.findByRole("button", { name: "Sign in" })).toBeInTheDocument();
    await expectPath("/login");
  });

  it("shows an error for a wrong password and lets the user try again", async () => {
    renderAt("/login");
    await signIn("trainer1", "wrong");

    expect(await screen.findByRole("alert")).toHaveTextContent("Incorrect username or password.");
    expect(window.location.pathname).toBe("/login");
    expect(screen.getByRole("button", { name: "Sign in" })).toBeEnabled();
  });

  it("tells a user without a role to contact the administrator", async () => {
    renderAt("/login");
    await signIn("norole");

    expect(await screen.findByRole("alert")).toHaveTextContent("Your account has no role yet");
    expect(tokenStorage.getAccess()).toBeNull();
  });

  it("disables the button and shows a loading text while signing in", async () => {
    let finish = () => {};
    const wait = new Promise<void>((resolve) => { finish = resolve; });
    client.defaults.adapter = async (config) => {
      await wait;
      return fakeBackend(config);
    };
    renderAt("/login");
    await signIn("admin1");

    expect(screen.getByRole("button", { name: "Signing in…" })).toBeDisabled();
    finish();
    await expectPath("/admin");
  });

  it("shows a 404 page for unknown paths", async () => {
    renderAt("/does-not-exist", "admin1");

    expect(await screen.findByText("Page not found")).toBeInTheDocument();
  });
});
