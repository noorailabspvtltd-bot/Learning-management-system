/// <reference types="vite/client" />

interface ImportMetaEnv {
  readonly VITE_API_BASE_URL?: string;
  /** TEMP: fake logged-in role for local dev (ADMIN | TRAINER | STUDENT). Removed in PR 2. */
  readonly VITE_DEV_ROLE?: string;
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
