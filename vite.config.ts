/// <reference types="vitest/config" />
import { defineConfig, type Plugin } from 'vite'
import react from '@vitejs/plugin-react'
import tailwind from '@tailwindcss/vite'
import { fileURLToPath } from 'node:url'

/** Counts visits (no cookies, no names) with Vercel Web Analytics, and only in builds made by Vercel: that script exists nowhere else. */
const visits = (): Plugin => ({
  name: 'visits', apply: 'build',
  transformIndexHtml: () => process.env.VERCEL ? [
    { tag: 'script', children: 'window.va=window.va||function(){(window.vaq=window.vaq||[]).push(arguments)}', injectTo: 'head' },
    { tag: 'script', attrs: { defer: true, src: '/_vercel/insights/script.js' }, injectTo: 'head' },
  ] : [],
})

export default defineConfig({
  base: './',
  plugins: [react(), tailwind(), visits()],
  resolve: { alias: { '@': fileURLToPath(new URL('./src', import.meta.url)) } },
  worker: { format: 'es' },
  build: { target: 'es2022', chunkSizeWarningLimit: 1600, assetsInlineLimit: 0 },
  server: { host: true, port: 5173 },
  test: { environment: 'node', include: ['src/**/*.test.ts'] },
})
