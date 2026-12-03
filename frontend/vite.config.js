import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// Same port as the old Create React App dev server, so the backend's
// COMPLYLITE_ALLOWED_ORIGINS (http://localhost:3000) still matches.
export default defineConfig({
  plugins: [react()],
  server: { port: 3000, strictPort: true },
  preview: { port: 3000, strictPort: true },
  test: {
    environment: 'jsdom',
    setupFiles: ['./src/test/setup.js'],
  },
});
