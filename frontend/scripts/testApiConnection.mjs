import fs from 'node:fs'
import path from 'node:path'
import axios from 'axios'

function loadEnvUrl() {
  const envPath = path.resolve(process.cwd(), '.env')
  if (fs.existsSync(envPath)) {
    const lines = fs.readFileSync(envPath, 'utf-8').split(/\r?\n/)
    for (const line of lines) {
      const match = line.match(/^\s*VITE_API_URL\s*=\s*(.+)\s*$/)
      if (match) {
        return match[1].trim().replace(/^["']|["']$/g, '')
      }
    }
  }
  return 'http://127.0.0.1:8000'
}

const baseURL = loadEnvUrl().replace(/\/+$/, '')

async function run() {
  console.log(`Testing BrandCraft FastAPI connection at ${baseURL}...`)
  const client = axios.create({
    baseURL,
    timeout: 10000,
    headers: { 'Content-Type': 'application/json' },
    proxy: false,
  })

  try {
    const [rootRes, healthRes] = await Promise.all([
      client.get('/'),
      client.get('/health'),
    ])

    console.log('GET / ->', rootRes.status, rootRes.data)
    console.log('GET /health ->', healthRes.status, healthRes.data)

    if (healthRes.data?.status !== 'healthy') {
      console.error('Backend reported non-healthy status:', healthRes.data)
      process.exit(1)
    }

    console.log('Frontend-to-Backend API connection test PASSED.')
  } catch (err) {
    console.error('Frontend-to-Backend API connection test FAILED:', err.message)
    process.exit(1)
  }
}

run()
