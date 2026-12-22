import { isAxiosError } from "axios";
import { useState, type FormEvent } from "react";
import { Navigate, useLocation, type Location } from "react-router-dom";
import { getApiErrorMessage } from "../api/client";
import AuthLoading from "../auth/AuthLoading";
import { NoRoleError } from "../auth/NoRoleError";
import { ROLE_HOME } from "../auth/types";
import { useAuth } from "../auth/useAuth";

const INPUT_CLASS =
  "mt-2 block h-12 w-full rounded-xl border border-[#e1e7f4] bg-white px-4 text-[14px] text-[#302b42] outline-none transition focus:border-[#7097f5] focus:ring-4 focus:ring-[#eaf1ff]";

function getLoginErrorMessage(error: unknown): string {
  if (error instanceof NoRoleError) return error.message;
  if (isAxiosError(error) && error.response?.status === 401) return "Incorrect username or password.";
  return getApiErrorMessage(error);
}

export default function LoginPage() {
  const { user, loading, login } = useAuth();
  const location = useLocation();
  const [username, setUsername] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [submitting, setSubmitting] = useState(false);

  if (loading) return <AuthLoading />;
  if (user) {
    // Go back to the page RequireRole stopped. If it belongs to another role, RequireRole corrects it.
    const from = (location.state as { from?: Location } | null)?.from;
    return <Navigate to={from ?? ROLE_HOME[user.role]} replace />;
  }

  const handleSubmit = async (event: FormEvent<HTMLFormElement>) => {
    event.preventDefault();
    setError("");
    setSubmitting(true);
    try {
      await login(username.trim(), password);
    } catch (caught) {
      setError(getLoginErrorMessage(caught));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="grid min-h-screen place-items-center bg-(image:--brand-gradient) px-4 py-10 text-[#1d2037]">
      <div className="w-full max-w-[420px] rounded-3xl bg-white p-8 shadow-[0_24px_60px_rgba(20,16,80,0.28)] sm:p-10">
        <div className="text-center">
          <img src="/noor-ai-mark.png" alt="Noor AI Labs logo" className="mx-auto h-16 w-16 object-contain" />
          <h1 className="mt-4 text-2xl font-bold tracking-[-0.02em]">Noor AI Labs LMS</h1>
          <p className="mt-1 text-[14px] text-[#596174]">Sign in to your account</p>
        </div>

        <form onSubmit={handleSubmit} className="mt-8 space-y-5">
          <label className="block text-[14px] font-semibold text-[#47415b]">
            Username
            <input
              className={INPUT_CLASS}
              autoComplete="username"
              autoCapitalize="none"
              autoFocus
              required
              value={username}
              onChange={(event) => setUsername(event.target.value)}
            />
          </label>
          <label className="block text-[14px] font-semibold text-[#47415b]">
            Password
            <input
              className={INPUT_CLASS}
              type="password"
              autoComplete="current-password"
              required
              value={password}
              onChange={(event) => setPassword(event.target.value)}
            />
          </label>

          {error && (
            <p role="alert" className="rounded-xl bg-red-50 px-4 py-3 text-[14px] font-medium text-red-700">
              {error}
            </p>
          )}

          <button
            type="submit"
            disabled={submitting}
            className="h-12 w-full rounded-xl bg-(image:--brand-gradient) text-[15px] font-semibold text-white transition hover:brightness-95 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#682be5] disabled:cursor-wait disabled:opacity-60"
          >
            {submitting ? "Signing in…" : "Sign in"}
          </button>
        </form>
      </div>
    </main>
  );
}
