import { defineConfig } from 'vite';

const proxy = {
  '/api': process.env.WAREHOUSE_API_URL || 'http://127.0.0.1:8000',
  '/webhook': process.env.WAREHOUSE_N8N_URL || 'http://127.0.0.1:5678',
};

export default defineConfig({
  server: { proxy },
  preview: { proxy },
});
