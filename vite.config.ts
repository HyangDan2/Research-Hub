import { defineConfig } from 'vite';
import react from '@vitejs/plugin-react';

// GitHub Pages project site: https://hyangdan2.github.io/Research-Hub/
// Every runtime asset URL must resolve under this base (BRAND_PROVENANCE §9).
export default defineConfig({
  base: '/Research-Hub/',
  plugins: [react()],
  build: {
    outDir: 'dist',
    sourcemap: false,
    assetsInlineLimit: 0,
  },
});
