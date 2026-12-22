import { act, cleanup, render, screen } from "@testing-library/react";
import { useEffect } from "react";
import { AxiosError, type AxiosAdapter, type InternalAxiosRequestConfig } from "axios";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { client } from "../api/client";
import { AuthProvider } from "./AuthContext";
import { NoRoleError } from "./NoRoleError";
import { tokenStorage } from "./tokenStorage";
import type { AuthContextValue, AuthUser } from "./types";
import { useAuth } from "./useAuth";

const trainer: AuthUser = {
  id: 7,
  username: "trainer1",
  role: "TRAINER",
  student_id: null,
  trainer_id: 3,
};

function ok(config: InternalAxiosRequestConfig, data: unknown) {
  return { data, status: 200, statusText: "OK", headers: {}, config };
}

const originalAdapter = client.defaults.adapter;
let adapter: ReturnType<typeof vi.fn<AxiosAdapter>>;
let auth: AuthContextValue;

function Probe() {
  const value = useAuth();
  useEffect(() => {
    auth = value;
  });
  return <p>{value.loading ? "loading" : (value.user?.username ?? "signed out")}</p>;
}

function renderWithAuth() {
  return render(
    <AuthProvider>
      <Probe />
    </AuthProvider>,
  );
}

describe("AuthContext", () => {
  beforeEach(() => {
    localStorage.clear();
    adapter = vi.fn<AxiosAdapter>(async (config) => {
      if (config.url === "/auth/token/") return ok(config, { access: "access-1", refresh: "refresh-1" });
      if (config.url === "/auth/me/") return ok(config, trainer);
      throw new Error(`Unexpected request ${config.url}`);
    });
    client.defaults.adapter = adapter;
  });

  afterEach(() => {
    cleanup();
    client.defaults.adapter = originalAdapter;
  });

  it("login stores the tokens and sets the user", async () => {
    renderWithAuth();
    expect(screen.getByText("signed out")).toBeInTheDocument();

    await act(() => auth.login("trainer1", "secret"));

    expect(JSON.parse(adapter.mock.calls[0][0].data as string)).toEqual({
      username: "trainer1",
      password: "secret",
    });
    expect(tokenStorage.getAccess()).toBe("access-1");
    expect(tokenStorage.getRefresh()).toBe("refresh-1");
    expect(auth.user).toEqual(trainer);
    expect(auth.role).toBe("TRAINER");
    expect(screen.getByText("trainer1")).toBeInTheDocument();
  });

  it("logout clears the tokens and the user", async () => {
    renderWithAuth();
    await act(() => auth.login("trainer1", "secret"));

    act(() => auth.logout());

    expect(tokenStorage.getAccess()).toBeNull();
    expect(tokenStorage.getRefresh()).toBeNull();
    expect(auth.user).toBeNull();
    expect(auth.role).toBeNull();
    expect(screen.getByText("signed out")).toBeInTheDocument();
  });

  it("restores the user from /me when a token exists on page load", async () => {
    tokenStorage.setTokens("access-1", "refresh-1");

    renderWithAuth();
    expect(screen.getByText("loading")).toBeInTheDocument();

    expect(await screen.findByText("trainer1")).toBeInTheDocument();
    expect(adapter.mock.calls[0][0].url).toBe("/auth/me/");
  });

  it("keeps the tokens when the server cannot be reached on page load", async () => {
    tokenStorage.setTokens("access-1", "refresh-1");
    adapter.mockRejectedValue(new AxiosError("Network Error", "ERR_NETWORK"));

    renderWithAuth();

    expect(await screen.findByText("signed out")).toBeInTheDocument();
    expect(tokenStorage.getAccess()).toBe("access-1");
  });

  it("does not call /me when there is no token", () => {
    renderWithAuth();

    expect(screen.getByText("signed out")).toBeInTheDocument();
    expect(adapter).not.toHaveBeenCalled();
  });

  it("does not log in a user without a role", async () => {
    adapter.mockImplementation(async (config) =>
      config.url === "/auth/me/"
        ? ok(config, { ...trainer, role: null })
        : ok(config, { access: "access-1", refresh: "refresh-1" }),
    );
    renderWithAuth();

    await act(() => expect(auth.login("norole", "secret")).rejects.toBeInstanceOf(NoRoleError));

    expect(auth.user).toBeNull();
    expect(tokenStorage.getAccess()).toBeNull();
  });

  it("logs out when the API client cannot refresh the token", async () => {
    renderWithAuth();
    await act(() => auth.login("trainer1", "secret"));
    adapter.mockImplementation(async (config) => {
      const response = { data: {}, status: 401, statusText: "Unauthorized", headers: {}, config };
      throw new AxiosError("Unauthorized", "ERR_BAD_REQUEST", config, null, response);
    });

    await act(async () => {
      await client.get("/students/").catch(() => {});
    });

    expect(auth.user).toBeNull();
    expect(tokenStorage.getAccess()).toBeNull();
  });
});
