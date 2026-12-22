import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import { client, setAuthFailureHandler, TOKEN_URL } from "../api/client";
import { AuthContext } from "./context";
import { NoRoleError } from "./NoRoleError";
import { tokenStorage } from "./tokenStorage";
import type { AuthContextValue, AuthUser, Role } from "./types";

export const ME_URL = "/auth/me/";

async function fetchMe(): Promise<AuthUser> {
  // /me returns role null for a user without a role group.
  const { data } = await client.get<Omit<AuthUser, "role"> & { role: Role | null }>(ME_URL);
  if (!data.role) throw new NoRoleError();
  return { ...data, role: data.role };
}

export function AuthProvider({ children }: { children: ReactNode }) {
  const [user, setUser] = useState<AuthUser | null>(null);
  // Only "loading" when there is a session to restore.
  const [loading, setLoading] = useState(() => Boolean(tokenStorage.getAccess()));

  const logout = useCallback(() => {
    tokenStorage.clear();
    setUser(null);
  }, []);

  // A failed token refresh in the API client logs the user out.
  useEffect(() => {
    setAuthFailureHandler(logout);
    return () => setAuthFailureHandler(() => {});
  }, [logout]);

  // On page load: restore the user if we have a token.
  useEffect(() => {
    let cancelled = false;
    if (!tokenStorage.getAccess()) return;
    fetchMe()
      .then((me) => {
        if (!cancelled) setUser(me);
      })
      .catch((error) => {
        // The API client already clears an expired login. Keep the tokens when the server
        // is only unreachable, so a reload restores the session.
        if (!cancelled && error instanceof NoRoleError) tokenStorage.clear();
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
