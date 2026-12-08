import axios from 'axios'

const API_BASE_URL = (import.meta.env.VITE_API_URL || 'http://127.0.0.1:8000').replace(/\/+$/, '')

/**
 * Extract a readable error message from Axios/FastAPI error responses.
 */
export function getApiErrorMessage(err, fallback = 'An unexpected error occurred.') {
  if (!err) return fallback

  if (err.friendlyMessage) return err.friendlyMessage

  const detail = err.response?.data?.detail
  if (typeof detail === 'string' && detail.trim()) {
    return detail
  }
  if (Array.isArray(detail) && detail.length > 0) {
    return detail
      .map((item) => {
        const field = Array.isArray(item.loc) ? item.loc[item.loc.length - 1] : ''
        return field ? `${field}: ${item.msg}` : item.msg
      })
      .join(' | ')
  }

  if (err.response?.data?.error) {
    return String(err.response.data.error)
  }

  if (err.code === 'ECONNABORTED') {
    return 'Request timed out while waiting for the FastAPI backend.'
  }

  if (err.code === 'ERR_NETWORK' || !err.response) {
    return `Unable to reach the FastAPI backend at ${API_BASE_URL}. Ensure uvicorn is running.`
  }

  return err.message || fallback
}

/**
 * Shared Axios instance configured for the BrandCraft FastAPI backend.
 */
const api = axios.create({
  baseURL: API_BASE_URL,
  timeout: 60000,
  headers: {
    'Content-Type': 'application/json',
  },
})

const TOKEN_STORAGE_KEY = 'brandcraft_token'

export function getStoredToken() {
  return window.localStorage.getItem(TOKEN_STORAGE_KEY) || ''
}

export function setStoredToken(token) {
  if (token) {
    window.localStorage.setItem(TOKEN_STORAGE_KEY, token)
  } else {
    window.localStorage.removeItem(TOKEN_STORAGE_KEY)
  }
}

api.interceptors.request.use(
  (config) => {
    const token = getStoredToken()
    if (token) {
      config.headers = config.headers || {}
      config.headers.Authorization = `Bearer ${token}`
    }
    return config
  },
  (error) => Promise.reject(error),
)

api.interceptors.response.use(
  (response) => response,
  (error) => {
    error.friendlyMessage = getApiErrorMessage(error)
    if (error.response?.status === 401 && getStoredToken()) {
      const url = error.config?.url || ''
      if (!url.includes('/api/users/login') && !url.includes('/api/users/register')) {
        setStoredToken('')
        window.dispatchEvent(new Event('brandcraft:unauthorized'))
      }
    }
    return Promise.reject(error)
  },
)

// ---------- 0. Authentication & Users ----------

export async function registerUser(payload) {
  const response = await api.post('/api/users/register', payload)
  return response.data
}

export async function loginUser(payload) {
  const response = await api.post('/api/users/login', payload)
  return response.data
}

export async function getCurrentUser() {
  const response = await api.get('/api/users/me')
  return response.data
}

export async function requestPasswordReset(email) {
  const response = await api.post('/api/users/forgot-password', { email })
  return response.data
}

export async function resetUserPassword(payload) {
  const response = await api.post('/api/users/reset-password', payload)
  return response.data
}

// ---------- 1. Health & Connection Test ----------

export async function checkBackendHealth() {
  const response = await api.get('/health', { timeout: 10000 })
  return response.data
}

export async function testApiConnection() {
  const startedAt = performance.now()
  const [rootResponse, healthResponse] = await Promise.all([
    api.get('/', { timeout: 10000 }),
    api.get('/health', { timeout: 10000 }),
  ])
  const latencyMs = Math.round(performance.now() - startedAt)

  return {
    connected: healthResponse.data?.status === 'healthy',
    baseUrl: API_BASE_URL,
    latencyMs,
    root: rootResponse.data,
    health: healthResponse.data,
  }
}

// ---------- 2. Dashboard Stats ----------

export async function getDashboardStats() {
  const response = await api.get('/api/dashboard/stats')
  return response.data
}

// ---------- 3. Brand Identity Generator ----------

export async function generateBrandIdentity(payload) {
  const response = await api.post('/api/brand/generate', payload)
  return response.data
}

export async function assignBrandToProject(identityId, projectId) {
  const response = await api.patch(`/api/brand/${identityId}/assign`, {
    project_id: Number(projectId),
  })
  return response.data
}

export async function saveFullBrandIdentity(payload) {
  const response = await api.post('/api/brand/save', payload)
  return response.data
}

export async function updateBrandIdentity(identityId, payload) {
  const response = await api.put(`/api/brand/${identityId}`, payload)
  return response.data
}

export async function getProjectBrandDossier(projectId) {
  const response = await api.get(`/api/brand/history/${projectId}`)
  return response.data
}

export async function deleteBrandIdentity(identityId) {
  await api.delete(`/api/brand/${identityId}`)
}

// ---------- 4. AI Content Generator ----------

export async function generateMarketingContent(payload) {
  const response = await api.post('/api/content/generate', payload)
  return response.data
}

export async function assignContentToProject(contentId, projectId) {
  const response = await api.patch(`/api/content/${contentId}/assign`, {
    project_id: Number(projectId),
  })
  return response.data
}

// ---------- 5. Visual Asset Generator ----------

export async function generateVisualAsset(payload) {
  const response = await api.post('/api/visual/generate', payload, { timeout: 120000 })
  return response.data
}

export async function generateVisualByType(endpointSlug, payload) {
  const response = await api.post(`/api/visual/${endpointSlug}`, payload, { timeout: 120000 })
  return response.data
}

export async function regenerateVisualAsset(payload) {
  const response = await api.post('/api/visual/regenerate', payload, { timeout: 120000 })
  return response.data
}

export async function getVisualHistory(projectId) {
  const response = await api.get(`/api/visual/history/${projectId}`)
  return response.data
}

export async function assignVisualToProject(assetId, projectId) {
  const response = await api.patch(`/api/visual/${assetId}/assign`, {
    project_id: Number(projectId),
  })
  return response.data
}

// ---------- 5B. Social Media OAuth & Publishing ----------

export async function getMetaOAuthUrl() {
  const response = await api.get('/api/social/oauth/url')
  return response.data
}

export async function listSocialAccounts() {
  const response = await api.get('/api/social/accounts')
  return response.data
}

export async function disconnectSocialAccount(accountId) {
  await api.delete(`/api/social/accounts/${accountId}`)
}

export async function saveSocialDraft(payload) {
  const response = await api.post('/api/social/drafts', payload)
  return response.data
}

export async function publishSocialPost(payload) {
  const response = await api.post('/api/social/publish', payload)
  return response.data
}

export async function listSocialPosts(projectId = null) {
  const url = projectId ? `/api/social/posts?project_id=${projectId}` : '/api/social/posts'
  const response = await api.get(url)
  return response.data
}

export function getAssetImageUrl(imageUrlOrPath) {
  if (!imageUrlOrPath) return ''
  if (imageUrlOrPath.startsWith('http://') || imageUrlOrPath.startsWith('https://')) {
    return imageUrlOrPath
  }
  const normalized = imageUrlOrPath.startsWith('/') ? imageUrlOrPath : `/${imageUrlOrPath}`
  return `${API_BASE_URL}${normalized}`
}

// ---------- 6. AI Chatbot ----------

export async function sendChatMessage(payload) {
  const response = await api.post('/api/chatbot/chat', payload)
  return response.data
}

// ---------- 7. RAG Knowledge Base ----------

export async function uploadRagDocument(projectId, file) {
  const formData = new FormData()
  formData.append('project_id', String(projectId))
  formData.append('file', file)

  const response = await api.post('/api/rag/upload', formData, {
    headers: {
      'Content-Type': 'multipart/form-data',
    },
    timeout: 120000,
  })
  return response.data
}

export async function queryRagDocuments(payload) {
  const response = await api.post('/api/rag/query', payload)
  return response.data
}

export async function listProjectDocuments(projectId) {
  const response = await api.get(`/api/rag/documents/${projectId}`)
  return response.data
}

export async function deleteRagDocument(documentId) {
  await api.delete(`/api/rag/documents/${documentId}`)
}

// ---------- 8. Brand Project Management ----------

export async function listProjects() {
  const response = await api.get('/api/projects/')
  return response.data
}

export async function getProjectDetail(projectId) {
  const response = await api.get(`/api/projects/${projectId}`)
  return response.data
}

export async function createProject(payload) {
  const response = await api.post('/api/projects/', payload)
  return response.data
}

export async function updateProject(projectId, payload) {
  const response = await api.put(`/api/projects/${projectId}`, payload)
  return response.data
}

export async function deleteProject(projectId) {
  await api.delete(`/api/projects/${projectId}`)
}

// ---------- 9. Branding Package PDF & ZIP Export ----------

export async function downloadBrandPackagePdf(projectId) {
  const response = await api.get(`/api/export/${projectId}/pdf`, {
    responseType: 'blob',
  })

  const disposition = response.headers['content-disposition'] || ''
  const match = disposition.match(/filename="?([^"]+)"?/)
  const filename = match ? match[1] : `brandcraft_project_${projectId}.pdf`

  return {
    blob: response.data,
    filename,
  }
}

export async function downloadBrandPackageZip(projectId) {
  const response = await api.get(`/api/export/${projectId}/zip`, {
    responseType: 'blob',
  })

  const disposition = response.headers['content-disposition'] || ''
  const match = disposition.match(/filename="?([^"]+)"?/)
  const filename = match ? match[1] : `brandcraft_project_${projectId}.zip`

  return {
    blob: response.data,
    filename,
  }
}

// ---------- 10. Groq Test & Extended AI Suite ----------

export async function testGroqConnection() {
  const response = await api.get('/api/groq/test', { timeout: 20000 })
  return response.data
}

export async function refineLogoConcept(payload) {
  const response = await api.post('/api/ai/logo-refine', payload, { timeout: 120000 })
  return response.data
}

export async function listLogoRefinements(projectId) {
  const response = await api.get(`/api/ai/logo-refine/${projectId}`)
  return response.data
}

export async function generateMoodboard(payload) {
  const response = await api.post('/api/ai/moodboard', payload, { timeout: 120000 })
  return response.data
}

export async function listMoodboards(projectId) {
  const response = await api.get(`/api/ai/moodboard/${projectId}`)
  return response.data
}

export async function runCompetitorAnalysis(payload) {
  const response = await api.post('/api/ai/competitor-analysis', payload)
  return response.data
}

export async function listCompetitorAnalyses(projectId) {
  const response = await api.get(`/api/ai/competitor-analysis/${projectId}`)
  return response.data
}

export async function runConsistencyCheck(payload) {
  const response = await api.post('/api/ai/consistency-check', payload)
  return response.data
}

export async function listConsistencyChecks(projectId) {
  const response = await api.get(`/api/ai/consistency-check/${projectId}`)
  return response.data
}

export async function generateCampaign(payload) {
  const response = await api.post('/api/ai/campaign', payload)
  return response.data
}

export async function listCampaigns(projectId) {
  const response = await api.get(`/api/ai/campaign/${projectId}`)
  return response.data
}

export async function generatePackagingDesign(payload) {
  const response = await api.post('/api/ai/packaging', payload, { timeout: 120000 })
  return response.data
}

export async function listPackagingDesigns(projectId) {
  const response = await api.get(`/api/ai/packaging/${projectId}`)
  return response.data
}

export async function generateWebsiteContent(payload) {
  const response = await api.post('/api/ai/website', payload)
  return response.data
}

export async function listWebsitePages(projectId) {
  const response = await api.get(`/api/ai/website/${projectId}`)
  return response.data
}

export async function analyzeSentiment(payload) {
  const response = await api.post('/api/ai/sentiment', payload)
  return response.data
}

export async function listSentimentAnalyses(projectId) {
  const response = await api.get(`/api/ai/sentiment/${projectId}`)
  return response.data
}

export async function generateGrowthAdvice(payload) {
  const response = await api.post('/api/ai/growth', payload)
  return response.data
}

export async function listGrowthAdvice(projectId) {
  const response = await api.get(`/api/ai/growth/${projectId}`)
  return response.data
}

export async function runMultilingualAssistant(payload) {
  const response = await api.post('/api/ai/multilingual', payload)
  return response.data
}

export { API_BASE_URL }
export default api
