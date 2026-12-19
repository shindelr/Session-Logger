import { defineConfig } from 'vitest/config'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'

// https://vitejs.dev/config/
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { tsconfigPaths: true },
  test: {
    dir: './src',
    environment: 'jsdom',
    setupFiles: './src/test-setup.ts',
    // Unit tests mock Supabase; placeholders let the client build without .env.local.
    env: { VITE_SUPABASE_URL: 'http://localhost:54321', VITE_SUPABASE_PUBLISHABLE_KEY: 'test-key' },
  },
  // Added a server proxy here to use relative urls for endpoints
  server: {
    proxy: {
      '/api': {
        target: process.env.API_URL ?? 'http://localhost:5001',
        changeOrigin: true,
        rewrite: (path) => path.replace(/^\/api/, ''),
      },
    },
  },
})
