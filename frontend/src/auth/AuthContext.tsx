import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import { client, setAuthFailureHandler, TOKEN_URL } from "../api/client";
import { AuthContext } from "./context";
import { getDevUser } from "./devUser";
import { tokenStorage } from "./tokenStorage";
import type { AuthContextValue, AuthUser } from "./types";

export const ME_URL = "/auth/me/";

async function fetchMe(): Promise<AuthUser> {
  const devUser = getDevUser(); // TEMP: remove in PR 2
  if (devUser) return devUser;
  const response = await client.get<AuthUser>(ME_URL);
  return response.data;
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  // Only "loading" when there is a session to restore.
  const [loading, setLoading] = useState(() => Boolean(getDevUser() || tokenStorage.getAccess()));

  const logout = useCallback(() => {
    tokenStorage.clear();
    setUser(null);
  }, []);

  // A failed token refresh in the API client logs the user out.
  useEffect(() => {
    setAuthFailureHandler(() => {
      if (getDevUser()) return; // TEMP: the fake dev user has no real token to refresh. Remove in PR 2.
      logout();
    });
    return () => setAuthFailureHandler(() => {});
  }, [logout]);

  // On page load: restore the user if we have a token.
  useEffect(() => {
    let cancelled = false;
    if (!getDevUser() && !tokenStorage.getAccess()) return; // TEMP getDevUser: remove in PR 2
    fetchMe()
      .then((me) => {
        if (!cancelled) setUser(me);
      })
      .catch(() => {
        if (!cancelled) tokenStorage.clear();
      })
      .finally(() => {
        if (!cancelled) setLoading(false);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  const login = useCallback(async (username: string, password: string) => {
    const response = await client.post<{ access: string; refresh: string }>(TOKEN_URL, {
      username,
      password,
    });
    tokenStorage.setTokens(response.data.access, response.data.refresh);
    try {
      setUser(await fetchMe());
    } catch (error) {
      tokenStorage.clear();
      throw error;
    }
  }, []);

  const value = useMemo<AuthContextValue>(
    () => ({ user, role: user?.role ?? null, loading, login, logout }),
    [user, loading, login, logout],
  );

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>;
}
