import axios, { type AxiosError, type InternalAxiosRequestConfig } from "axios";
import { tokenStorage } from "../auth/tokenStorage";

export const TOKEN_URL = "/auth/token/";
export const REFRESH_URL = "/auth/token/refresh/";

// The single axios client for the whole app.
export const client = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL ?? "/api",
  // The backend also accepts Django session logins, so keep cookies + CSRF working.
  withCredentials: true,
  withXSRFToken: true,
  xsrfCookieName: "csrftoken",
  xsrfHeaderName: "X-CSRFToken",
});

let onAuthFailure: () => void = () => {};

/** AuthContext registers its logout here so a failed refresh logs the user out. */
export function setAuthFailureHandler(handler: () => void) {
  onAuthFailure = handler;
}

function isTokenEndpoint(url?: string) {
  return url === TOKEN_URL || url === REFRESH_URL;
}

client.interceptors.request.use((config) => {
  const token = tokenStorage.getAccess();
  if (token && !isTokenEndpoint(config.url)) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

// An expired token is normally a 401. Views that list SessionAuthentication first (batches)
// answer 403 instead, with the code "token_not_valid". Any other 403 is a real "no permission".
function isExpiredLogin(error: AxiosError) {
  const status = error.response?.status;
  const code = (error.response?.data as { code?: string } | undefined)?.code;
  return status === 401 || (status === 403 && code === "token_not_valid");
}

// Several requests can fail with 401 at the same time; they share one refresh call.
let refreshPromise: Promise<string> | null = null;

async function refreshAccessToken(): Promise<string> {
  const refresh = tokenStorage.getRefresh();
  if (!refresh) throw new Error("No refresh token");
  const response = await client.post<{ access: string; refresh?: string }>(REFRESH_URL, { refresh });
  tokenStorage.setTokens(response.data.access, response.data.refresh);
  return response.data.access;
}

type RetryableConfig = InternalAxiosRequestConfig & { _retried?: boolean };

client.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const original = error.config as RetryableConfig | undefined;
    if (
      !isExpiredLogin(error) ||
      !original ||
      original._retried ||
      isTokenEndpoint(original.url)
    ) {
      return Promise.reject(error);
    }

    original._retried = true;
    try {
      refreshPromise ??= refreshAccessToken().finally(() => {
        refreshPromise = null;
      });
      const access = await refreshPromise;
      original.headers.Authorization = `Bearer ${access}`;
      return client(original);
    } catch {
      tokenStorage.clear();
      onAuthFailure();
      return Promise.reject(error);
    }
  },
);

export function getApiErrorMessage(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data: unknown = error.response?.data;
    if (data && typeof data === "object" && "detail" in data && typeof data.detail === "string") {
      return data.detail;
    }
    if (error.response?.status === 400 && data && typeof data === "object") {
      return Object.entries(data)
        .map(([field, messages]) => {
          const value = Array.isArray(messages) ? messages.join(", ") : String(messages);
          return `${field}: ${value}`;
        })
        .join(" ");
    }
    if (error.response?.status === 401) return "Your session has expired. Please sign in again.";
    if (error.response?.status === 403) return "You do not have permission to perform this action.";
    if (error.response?.status === 404) return "The requested API resource was not found.";
    if (error.response && error.response.status >= 500) return "The server is unavailable right now. Please try again later.";
    if (!error.response) return "Unable to reach the server. Check your connection and try again.";
  }

  return "Something went wrong while communicating with the server.";
}

export default client;
