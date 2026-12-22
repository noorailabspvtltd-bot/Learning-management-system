import type { ReactNode } from "react";
import { Navigate, useLocation } from "react-router-dom";
import AuthLoading from "./AuthLoading";
import { ROLE_HOME, type Role } from "./types";
import { useAuth } from "./useAuth";

type RequireRoleProps = {
  roles: Role[];
  children: ReactNode;
};

/** Shows the page only to the given roles. This is navigation, not security: the API must check permissions itself. */
export default function RequireRole({ roles, children }: RequireRoleProps) {
  const { user, loading } = useAuth();
  const location = useLocation();

  if (loading) return <AuthLoading />;
  // The login page sends the user back to `from` after signing in.
  if (!user) return <Navigate to="/login" replace state={{ from: location }} />;
  if (!roles.includes(user.role)) return <Navigate to={ROLE_HOME[user.role]} replace />;
  return children;
}
