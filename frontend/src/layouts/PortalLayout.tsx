import { LogOut, Search } from "lucide-react";
import { NavLink, Outlet } from "react-router-dom";
import { useAuth } from "../auth/useAuth";
import type { MenuItem } from "./menus";

type PortalLayoutProps = {
  /** Shown under the brand name, e.g. "Admin". */
  portalName: string;
  menu: MenuItem[];
};

const ROLE_LABEL = { ADMIN: "Admin", TRAINER: "Trainer", STUDENT: "Student" } as const;

// Shared Noor AI Labs shell for the Admin, Trainer and Student portals.
export default function PortalLayout({ portalName, menu }: PortalLayoutProps) {
  const { user, role, logout } = useAuth();
  const displayName = user?.username ?? "Guest";

  return (
    <div className="flex min-h-screen bg-[#f8faff] text-[#1d2037]">
      <aside className="sticky top-0 hidden h-screen w-[300px] shrink-0 overflow-y-auto border-r border-[#efebf5] bg-white px-4 py-5 md:block">
        <div className="mb-8 flex items-center gap-3 px-2">
          <img
            src="/noor-ai-mark.png"
            alt="Noor AI Labs logo"
            className="h-12 w-12 rounded-xl border border-[#e9edff] bg-white object-cover shadow-[0_3px_12px_rgba(58,77,168,0.12)]"
          />
          <div>
            <p className="text-[17px] font-bold leading-tight tracking-[-0.02em] text-[#171525]">Noor AI Labs</p>
            <p className="mt-0.5 text-[13px] font-medium text-[#77728a]">LMS - {portalName}</p>
          </div>
        </div>
        <nav aria-label={`${portalName} navigation`} className="space-y-1.5">
          {menu.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.end}
                className={({ isActive }) =>
                  `flex items-center gap-3 rounded-xl px-3 py-2.5 text-[15px] font-medium transition-colors ${
                    isActive
                      ? "bg-[linear-gradient(100deg,#e8f3ff_0%,#f1edff_100%)] text-[#4434a6] font-semibold shadow-[inset_3px_0_0_#1473f9]"
                      : "text-[#596174] hover:bg-[#f5f8ff] hover:text-[#29253c]"
                  }`
                }
              >
                <Icon size={20} strokeWidth={1.9} />
                {item.label}
              </NavLink>
            );
          })}
        </nav>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex flex-col gap-3 border-b border-[#efebf5] bg-white px-4 py-3 sm:flex-row sm:items-center sm:justify-between sm:px-8 sm:py-4">
          <div className="relative w-full max-w-[700px] sm:flex-1">
            <Search size={19} className="absolute left-4 top-1/2 -translate-y-1/2 text-[#79738d]" />
            <input
              className="h-12 w-full rounded-xl border border-[#e3e9f7] bg-[#fbfcff] pl-11 pr-4 text-[14px] text-[#302c40] shadow-[0_2px_10px_rgba(57,83,145,0.05)] outline-none transition placeholder:text-[#89839a] focus:border-[#7097f5] focus:ring-4 focus:ring-[#eaf1ff]"
              placeholder="Search students, batches, assignments..."
            />
          </div>
          <div className="ml-0 flex items-center gap-4 self-end sm:ml-6 sm:self-auto">
            <div className="flex items-center gap-2.5">
              <div className="flex h-9 w-9 items-center justify-center rounded-full bg-[#eeeaff] text-[15px] font-bold uppercase text-[#5424cc] ring-2 ring-[#f4f2ff]">
                {displayName.charAt(0)}
              </div>
              <div className="leading-tight">
                <p className="text-[15px] font-semibold text-[#252238]">{displayName}</p>
                <p className="text-[12px] font-medium text-[#77728a]">{role ? ROLE_LABEL[role] : ""}</p>
              </div>
            </div>
            <button
              type="button"
              onClick={logout}
              className="flex items-center gap-2 rounded-xl border border-[#e3e9f7] px-3 py-2 text-[14px] font-semibold text-[#4434a6] transition hover:bg-[#f5f8ff]"
            >
              <LogOut size={17} strokeWidth={1.9} />
              Logout
            </button>
          </div>
        </header>
        {/* The course module still ships its own sidebar; the portal menu replaces it. */}
        <main className="flex-1 p-8 [&_.course-module>.sidebar]:hidden!">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
