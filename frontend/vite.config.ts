import tailwindcss from "@tailwindcss/vite";
import react from '@vitejs/plugin-react'
import { defineConfig, loadEnv } from 'vite'
import { configDefaults } from 'vitest/config'

// https://vite.dev/config/
export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')

  return {
    plugins: [react(), tailwindcss()],
    test: {
      // batchDates.test.mjs runs with Node's test runner (npm run test:batch-date)
      exclude: [...configDefaults.exclude, 'src/utils/batchDates.test.mjs'],
    },
    server: {
      proxy: {
        '/api': {
          target: env.VITE_DJANGO_SERVER_URL || 'http://localhost:8000',
          changeOrigin: true,
        },
      },
    },
  }
})
