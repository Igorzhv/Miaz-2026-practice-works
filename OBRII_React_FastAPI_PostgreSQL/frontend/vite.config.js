import { defineConfig } from 'vite';
import { resolve } from 'node:path';
export default defineConfig({
  base: '/react-assets/',
  build: { outDir: 'dist', assetsDir: 'assets', emptyOutDir: true },
  server: { port: 5173, strictPort: true, proxy: {
    '/legacy': 'http://127.0.0.1:8000',
    '/assets': 'http://127.0.0.1:8000',
    '/health': 'http://127.0.0.1:8000',
    '/stats': 'http://127.0.0.1:8000',
    '/expanded-stats': 'http://127.0.0.1:8000',
    '/events': 'http://127.0.0.1:8000',
    '/incidents': 'http://127.0.0.1:8000',
    '/documents': 'http://127.0.0.1:8000',
    '/audit': 'http://127.0.0.1:8000',
    '/reset-demo': 'http://127.0.0.1:8000',
    '/ws': { target: 'ws://127.0.0.1:8000', ws: true }
  }}
});
