import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

export default defineConfig(({ mode }) => {
  const env = loadEnv(mode, process.cwd(), '')
  const target = env.VITE_PROXY_TARGET || 'http://localhost:8000'
  // When the backend is down/restarting, Vite would answer with an empty 500.
  // Return a 503 with a readable message instead.
  const configure = (proxy) => {
    proxy.on('error', (_err, _req, res) => {
      if (res && 'writeHead' in res && !res.headersSent) {
        res.writeHead(503, { 'Content-Type': 'application/json' })
        res.end(JSON.stringify({ detail: `Cannot reach the ShopKart server at ${target}. Make sure the backend is running, then try again.` }))
      }
    })
  }
  return {
    plugins: [react()],
    server: {
      port: 5173,
      proxy: {
        '/api': { target, changeOrigin: true, configure },
        '/uploads': { target, changeOrigin: true, configure },
      },
    },
  }
})
