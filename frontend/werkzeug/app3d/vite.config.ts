import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';
import path from 'node:path';

export default defineConfig({
  root: __dirname,
  base: './',
  plugins: [react()],
  resolve: { alias: { '@': path.resolve(__dirname, '../../src') } },
  build: {
    outDir: process.env.APP3D_AUS ?? '/tmp/fitness-app3d',
    emptyOutDir: true,
    // Feste Namen ohne Pruefsumme: das Ziel ist ein Git-Baum, und wechselnde
    // Namen hinterliessen bei jedem Lauf tote Dateien.
    rollupOptions: { output: { entryFileNames: 'figur.js', chunkFileNames: '[name].js', assetFileNames: '[name][extname]' } },
    chunkSizeWarningLimit: 1200,
  },
  worker: { rollupOptions: { output: { entryFileNames: '[name].js' } } },
});
