import { AxiosError, type AxiosAdapter, type InternalAxiosRequestConfig } from "axios";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { tokenStorage } from "../auth/tokenStorage";
import { client, REFRESH_URL, setAuthFailureHandler } from "./client";

function ok(config: InternalAxiosRequestConfig, data: unknown = {}) {
  return { data, status: 200, statusText: "OK", headers: {}, config };
}

function failed(config: InternalAxiosRequestConfig, status: number, data: unknown = {}) {
  const response = { data, status, statusText: "", headers: {}, config };
  return new AxiosError("Request failed", "ERR_BAD_REQUEST", config, null, response);
}

const unauthorized = (config: InternalAxiosRequestConfig) => failed(config, 401);

const originalAdapter = client.defaults.adapter;
let adapter: ReturnType<typeof vi.fn<AxiosAdapter>>;

describe("API client", () => {
  beforeEach(() => {
    localStorage.clear();
    adapter = vi.fn<AxiosAdapter>();
    client.defaults.adapter = adapter;
  });

  afterEach(() => {
    client.defaults.adapter = originalAdapter;
    setAuthFailureHandler(() => {});
  });

  it("adds the Bearer token to requests", async () => {
    tokenStorage.setTokens("access-1", "refresh-1");
    adapter.mockImplementation(async (config) => ok(config));

    await client.get("/students/");

    expect(adapter.mock.calls[0][0].headers.Authorization).toBe("Bearer access-1");
  });

  it("does not send an Authorization header when logged out", async () => {
    adapter.mockImplementation(async (config) => ok(config));

    await client.get("/students/");

    expect(adapter.mock.calls[0][0].headers.Authorization).toBeUndefined();
  });

  it("refreshes the token once on a 401 and retries the request", async () => {
    tokenStorage.setTokens("expired", "refresh-1");
    adapter.mockImplementation(async (config) => {
      if (config.url === REFRESH_URL) return ok(config, { access: "access-2" });
      if (config.headers.Authorization === "Bearer expired") throw unauthorized(config);
      return ok(config, { results: ["ok"] });
    });

    const response = await client.get("/students/");

    expect(response.data).toEqual({ results: ["ok"] });
    const urls = adapter.mock.calls.map(([config]) => config.url);
    expect(urls).toEqual(["/students/", REFRESH_URL, "/students/"]);
    expect(JSON.parse(adapter.mock.calls[1][0].data as string)).toEqual({ refresh: "refresh-1" });
    expect(adapter.mock.calls[2][0].headers.Authorization).toBe("Bearer access-2");
    expect(tokenStorage.getAccess()).toBe("access-2");
    expect(tokenStorage.getRefresh()).toBe("refresh-1");
  });

  it("also refreshes when an expired token is answered with 403 token_not_valid", async () => {
    tokenStorage.setTokens("expired", "refresh-1");
    adapter.mockImplementation(async (config) => {
      if (config.url === REFRESH_URL) return ok(config, { access: "access-2" });
      if (config.headers.Authorization === "Bearer expired") throw failed(config, 403, { code: "token_not_valid" });
      return ok(config, { results: ["ok"] });
    });

    const response = await client.get("/batches/");

    expect(response.data).toEqual({ results: ["ok"] });
    expect(tokenStorage.getAccess()).toBe("access-2");
  });

  it("does not refresh or log out on a normal 403", async () => {
    tokenStorage.setTokens("access-1", "refresh-1");
    adapter.mockImplementation(async (config) => {
      throw failed(config, 403, { detail: "You do not have permission to perform this action." });
    });

    await expect(client.get("/batches/")).rejects.toMatchObject({ response: { status: 403 } });

    expect(adapter).toHaveBeenCalledOnce();
    expect(tokenStorage.getAccess()).toBe("access-1");
  });

  it("shares one refresh call between requests that fail at the same time", async () => {
    tokenStorage.setTokens("expired", "refresh-1");
    adapter.mockImplementation(async (config) => {
      if (config.url === REFRESH_URL) return ok(config, { access: "access-2" });
      if (config.headers.Authorization === "Bearer expired") throw unauthorized(config);
      return ok(config);
    });

    await Promise.all([client.get("/students/"), client.get("/batches/")]);

    const refreshCalls = adapter.mock.calls.filter(([config]) => config.url === REFRESH_URL);
    expect(refreshCalls).toHaveLength(1);
  });

  it("logs out when the refresh fails", async () => {
    tokenStorage.setTokens("expired", "bad-refresh");
    const onAuthFailure = vi.fn();
    setAuthFailureHandler(onAuthFailure);
    adapter.mockImplementation(async (config) => {
      throw unauthorized(config);
    });

    await expect(client.get("/students/")).rejects.toMatchObject({ response: { status: 401 } });

    const urls = adapter.mock.calls.map(([config]) => config.url);
    expect(urls).toEqual(["/students/", REFRESH_URL]);
    expect(onAuthFailure).toHaveBeenCalledOnce();
    expect(tokenStorage.getAccess()).toBeNull();
    expect(tokenStorage.getRefresh()).toBeNull();
  });

  it("does not retry the same request twice", async () => {
    tokenStorage.setTokens("expired", "refresh-1");
    adapter.mockImplementation(async (config) => {
      if (config.url === REFRESH_URL) return ok(config, { access: "access-2" });
      throw unauthorized(config);
    });

    await expect(client.get("/students/")).rejects.toMatchObject({ response: { status: 401 } });

    const studentCalls = adapter.mock.calls.filter(([config]) => config.url === "/students/");
    expect(studentCalls).toHaveLength(2);
  });
});
