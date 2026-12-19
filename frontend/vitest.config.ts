import react from "@vitejs/plugin-react";
import { configDefaults, defineConfig } from "vitest/config";

export default defineConfig({
  plugins: [react()],
  test: {
    environment: "jsdom",
    setupFiles: "./src/test/setup.ts",
    // batchDates.test.mjs runs with Node's test runner (npm run test:batch-date)
    exclude: [...configDefaults.exclude, "src/utils/batchDates.test.mjs"],
  },
});
