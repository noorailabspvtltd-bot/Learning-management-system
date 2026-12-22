import { useAuth } from "../../auth/useAuth";

// Simple placeholder dashboard. Real dashboards come next sprint.
export default function WelcomeDashboard({ portalName }: { portalName: string }) {
  const { user, role } = useAuth();
  return (
    <section className="rounded-2xl border border-[#efebf5] bg-white p-8 shadow-[0_2px_10px_rgba(57,83,145,0.05)]">
      <h1 className="text-2xl font-bold text-[#171525]">Welcome, {user?.username ?? "there"}</h1>
      <p className="mt-2 text-[15px] text-[#596174]">
        {portalName} portal · Role: <span className="font-semibold">{role ?? "—"}</span>
      </p>
    </section>
  );
}
