import { Navigate } from "react-router-dom";
import { ROLE_HOME } from "../auth/types";
import { useAuth } from "../auth/useAuth";

// "/" sends the logged-in user to their own portal.
export default function HomeRedirect() {
  const { user, loading } = useAuth();
  if (loading) return <p className="p-8 text-sm text-[#6c6680]">Loading…</p>;
  if (user) return <Navigate to={ROLE_HOME[user.role]} replace />;
  // The /login page arrives in PR 2 (feat/login-page).
  return (
    <main className="grid min-h-screen place-items-center bg-[#f8faff] p-8 text-center text-[#1d2037]">
      <div>
        <h1 className="text-2xl font-bold">You are signed out</h1>
        <p className="mt-2 text-[#596174]">The login page is coming soon.</p>
      </div>
    </main>
  );
}
