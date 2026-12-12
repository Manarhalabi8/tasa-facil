import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// En Docker el proxy apunta al servicio "web" (VITE_PROXY_TARGET).
// En local apunta a http://localhost:8000.
const target = process.env.VITE_PROXY_TARGET || 'http://localhost:8000';

export default defineConfig({
  plugins: [react()],
  server: {
    host: true,
    port: 5173,
    proxy: {
      '/api': {
        target,
        changeOrigin: true,
      },
      '/media': {
        target,
        changeOrigin: true,
      },
    },
  },
});
