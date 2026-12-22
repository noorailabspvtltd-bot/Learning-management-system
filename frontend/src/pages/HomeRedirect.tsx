import { Navigate } from "react-router-dom";
import AuthLoading from "../auth/AuthLoading";
import { ROLE_HOME } from "../auth/types";
import { useAuth } from "../auth/useAuth";

// "/" sends the logged-in user to their own portal, and everyone else to the login page.
export default function HomeRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <AuthLoading />;
  return <Navigate to={user ? ROLE_HOME[user.role] : "/login"} replace />;
}
