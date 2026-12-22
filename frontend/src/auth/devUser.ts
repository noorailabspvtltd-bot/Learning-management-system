// TEMP: fake user for local development until Rohit's /api/auth/me/ is merged.
// Set VITE_DEV_ROLE=ADMIN, TRAINER or STUDENT in frontend/.env.local.
// Only works in `npm run dev`, never in a production build. Remove in PR 2 (feat/login-page).
import type { AuthUser, Role } from "./types";

const ROLES: Role[] = ["ADMIN", "TRAINER", "STUDENT"];

export function getDevUser(): AuthUser | null {
  const role = ROLES.find((r) => r === import.meta.env.VITE_DEV_ROLE?.toUpperCase());
  if (!import.meta.env.DEV || !role) return null;
  return {
    id: 0,
    username: `dev_${role.toLowerCase()}`,
    role,
    student_id: role === "STUDENT" ? 1 : null,
    trainer_id: role === "TRAINER" ? 1 : null,
  };
}
