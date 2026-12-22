import { isAxiosError } from "axios";
import { useLayoutEffect, useRef, useState, type CSSProperties, type FormEvent } from "react";
import { Navigate, useLocation, type Location } from "react-router-dom";
import { getApiErrorMessage } from "../../api/client";
import AuthLoading from "../../auth/AuthLoading";
import { NoRoleError } from "../../auth/NoRoleError";
import { ROLE_HOME } from "../../auth/types";
import { useAuth } from "../../auth/useAuth";
import Globe from "./Globe";
import { REST_CLIP, sweepIn, sweepOut } from "./sweep";
import "./LoginPage.css";

const INPUT_CLASS =
  "mt-2 block h-12 w-full rounded-xl border border-[#e1e7f4] bg-white px-4 text-[14px] text-[#302b42] outline-none transition focus:border-[#7097f5] focus:ring-4 focus:ring-[#eaf1ff]";

/** Puts the parts of the page in order: each step fades in a little later. */
const step = (n: number) => ({ "--step": n }) as CSSProperties;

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

  const cardRef = useRef<HTMLDivElement>(null);
  const panelRef = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    const animation = panelRef.current && sweepIn(panelRef.current);
    return () => animation?.cancel();
  }, [loading]);

  if (loading) return <AuthLoading />;
  // While submitting, a user means the login worked and the closing animation is playing.
  if (user && !submitting) {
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
      if (cardRef.current && panelRef.current) await sweepOut(cardRef.current, panelRef.current);
    } catch (caught) {
      setError(getLoginErrorMessage(caught));
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <main className="signin-page">
      <div ref={cardRef} className={`signin-card ${user ? "signin-leaving" : ""}`}>
        <div ref={panelRef} className="signin-panel" style={{ "--signin-rest-clip": REST_CLIP } as CSSProperties} />
        <Globe className="signin-globe-large" />
        <Globe className="signin-globe-medium" />
        <Globe className="signin-globe-small" />

        <section className="signin-welcome">
          <div className="signin-reveal flex items-center gap-3" style={step(0)}>
            <img src="/noor-ai-mark.png" alt="" className="h-10 w-10 rounded-xl bg-white object-contain p-1" />
            <span className="text-[16px] font-bold">Noor AI Labs</span>
          </div>
          <p className="signin-reveal mt-12 text-[34px] font-extrabold uppercase leading-tight" style={step(1)}>
            Welcome back
          </p>
          <p className="signin-reveal mt-2 text-[14px] font-semibold text-white/90" style={step(2)}>
            Your learning space, in one place
          </p>
        </section>

        <section className="signin-form">
          <div className="signin-reveal" style={step(1)}>
            <img
              src="/noor-ai-mark.png"
              alt="Noor AI Labs logo"
              className="mx-auto mb-4 h-16 w-16 object-contain md:hidden"
            />
            <h1 className="text-center text-2xl font-bold tracking-[-0.02em] md:text-left">Sign in</h1>
            <p className="mt-1 text-center text-[14px] text-[#596174] md:text-left">Use your Noor AI Labs LMS account</p>
          </div>

          <form onSubmit={handleSubmit} className="mt-8 space-y-5">
            <label className="signin-reveal block text-[14px] font-semibold text-[#47415b]" style={step(2)}>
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
            <label className="signin-reveal block text-[14px] font-semibold text-[#47415b]" style={step(3)}>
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

            <div className="signin-reveal" style={step(4)}>
              <button
                type="submit"
                disabled={submitting}
                className="h-12 w-full rounded-xl bg-(image:--brand-gradient) text-[15px] font-semibold text-white transition hover:brightness-95 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-[#682be5] disabled:cursor-wait disabled:opacity-60"
              >
                {submitting ? "Signing in…" : "Sign in"}
              </button>
            </div>
          </form>
        </section>
      </div>
    </main>
  );
}
