import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig({
  plugins: [react()],
  server: {
    host: '0.0.0.0',
    port: 5173,
    allowedHosts: true, // accept the sandbox preview host
    proxy: {
      // Dev convenience: /api and /webhooks -> FastAPI. In prod, VITE_API_URL is used instead.
      '/api': 'http://localhost:8000',
      '/webhooks': 'http://localhost:8000',
    },
  },
})
