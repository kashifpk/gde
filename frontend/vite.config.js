/// <reference types="vitest" />

import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue';
import vuetify from 'vite-plugin-vuetify';

// https://vitejs.dev/config/
export default defineConfig({
  clearScreen: false,
  css: {
    devSourcemap: true,
  },
  plugins: [
    vue(),
    vuetify({ autoImport: true }),
  ],
  build: {
    target: "esnext",
    outDir: 'dist',
    emptyOutDir: true,
  },
  server: {
    port: 3333,
    proxy: {
      '/api': {
        target: 'http://localhost:7777',
        changeOrigin: true,
      }
    }
  },
  test: {
    environment: 'jsdom',
    include: ['js_tests/*.{test,spec}.{js,mjs,cjs,ts,mts,cts,jsx,tsx}']
  }
})
