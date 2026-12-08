import apiClient from './apiClient'

/**
 * Placeholder service layer for future BrandCraft AI backend endpoints
 * (Groq Cloud LLMs, Stable Diffusion visuals, RAG embeddings, and SQLite3 persistence).
 * Currently returns structured placeholder promises without making network calls.
 */
export const brandService = {
  // Future endpoint: POST /identity/generate
  generateBrandIdentity: async (payload) => {
    void apiClient
    return { status: 'placeholder', payload }
  },

  // Future endpoint: POST /content/generate
  generateMarketingContent: async (payload) => {
    void apiClient
    return { status: 'placeholder', payload }
  },

  // Future endpoint: POST /visuals/generate
  generateVisualAsset: async (payload) => {
    void apiClient
    return { status: 'placeholder', payload }
  },

  // Future endpoint: POST /rag/chat
  queryBrandAssistant: async (payload) => {
    void apiClient
    return { status: 'placeholder', payload }
  },

  // Future endpoint: GET /projects
  listProjects: async () => {
    void apiClient
    return { status: 'placeholder', projects: [] }
  },

  // Future endpoint: GET /projects/:id/export-pdf
  exportBrandPackagePdf: async (projectId) => {
    void apiClient
    return { status: 'placeholder', projectId }
  },
}
