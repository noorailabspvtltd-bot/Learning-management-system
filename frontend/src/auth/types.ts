export type Role = "ADMIN" | "TRAINER" | "STUDENT";

// Matches the /api/auth/me/ response agreed with Rohit.
export type AuthUser = {
  id: number;
  username: string;
  role: Role;
  student_id: number | null;
  trainer_id: number | null;
};

export type AuthContextValue = {
  user: AuthUser | null;
  role: Role | null;
  loading: boolean;
  login: (username: string, password: string) => Promise<void>;
  logout: () => void;
};

export const ROLE_HOME: Record<Role, string> = {
  ADMIN: "/admin",
  TRAINER: "/trainer",
  STUDENT: "/student",
};
