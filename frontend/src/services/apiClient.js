import axios from 'axios'

/**
 * Base Axios instance configured for future BrandCraft Python backend integration.
 * Set VITE_API_BASE_URL in a .env file when connecting to the backend server.
 */
const rootUrl = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '')

const apiClient = axios.create({
  baseURL: import.meta.env.VITE_API_BASE_URL || `${rootUrl}/api`,
  timeout: 30000,
  headers: {
    'Content-Type': 'application/json',
  },
})

export default apiClient
