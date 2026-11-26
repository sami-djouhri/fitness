import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'node:path';

// Eigener Bau nur für die Probebühne; landet in /tmp, nie im Image.
export default defineConfig({
  root: __dirname,
  base: './',
  plugins: [react()],
  resolve: { alias: { '@': path.resolve(__dirname, '../../src') } },
  build: { outDir: process.env.BUEHNE_AUS ?? '/tmp/fitness-buehne', emptyOutDir: true },
});
