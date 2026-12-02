import { defineConfig } from 'vite'
import react from '@vitejs/plugin-react'
import tailwindcss from '@tailwindcss/vite'
import fs from 'fs'
import path from 'path'
import { fileURLToPath } from 'url'

const __dirname = path.dirname(fileURLToPath(import.meta.url))
const imagesDir = path.resolve(__dirname, 'images')

function contentType(filePath) {
  const ext = path.extname(filePath).toLowerCase()
  if (ext === '.jpg' || ext === '.jpeg') return 'image/jpeg'
  if (ext === '.png') return 'image/png'
  if (ext === '.webp') return 'image/webp'
  if (ext === '.gif') return 'image/gif'
  if (ext === '.svg') return 'image/svg+xml'
  return 'application/octet-stream'
}

/** Serve / copy repo-root `images/` as `/images/...` (stock photos + logos). */
function rootImages() {
  return {
    name: 'root-images',
    configureServer(server) {
      server.middlewares.use((req, res, next) => {
        if (!req.url?.startsWith('/images/')) return next()
        const rel = decodeURIComponent(req.url.replace(/^\/images\//, '').split('?')[0])
        const file = path.resolve(imagesDir, rel)
        if (!file.startsWith(imagesDir) || !fs.existsSync(file) || !fs.statSync(file).isFile()) {
          return next()
        }
        res.setHeader('Content-Type', contentType(file))
        res.setHeader('Cache-Control', 'public, max-age=0')
        fs.createReadStream(file).pipe(res)
      })
    },
    closeBundle() {
      if (!fs.existsSync(imagesDir)) return
      const outDir = path.resolve(__dirname, 'dist', 'images')
      fs.mkdirSync(path.dirname(outDir), { recursive: true })
      fs.cpSync(imagesDir, outDir, { recursive: true })
    },
  }
}

export default defineConfig({
  plugins: [react(), tailwindcss(), rootImages()],
  server: {
    port: 5173,
    proxy: {
      '/api': {
        // Backend lives in a separate repo: D:\Rahbin\Motive_Customs_Backend
        // Port 8000 is often reserved by Windows Hyper-V; use 8765 locally.
        target: 'http://127.0.0.1:8765',
        changeOrigin: true,
      },
      // Do not proxy /admin — that path is the React shop admin SPA.
      // Django's built-in admin remains at http://127.0.0.1:8765/admin/
      '/media': {
        target: 'http://127.0.0.1:8765',
        changeOrigin: true,
      },
    },
  },
  publicDir: 'public',
})
