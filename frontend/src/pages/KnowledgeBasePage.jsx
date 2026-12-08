import { useCallback, useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import {
  BookOpen,
  Upload,
  Trash2,
  Search,
  FileText,
  Loader2,
  AlertCircle,
} from 'lucide-react'
import {
  deleteRagDocument,
  getApiErrorMessage,
  listProjectDocuments,
  listProjects,
  queryRagDocuments,
  uploadRagDocument,
} from '../services/api'

const ALLOWED_EXTENSIONS = ['.pdf', '.txt', '.docx']

export default function KnowledgeBasePage() {
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [documents, setDocuments] = useState([])
  const [loadingDocs, setLoadingDocs] = useState(false)

  const [selectedFile, setSelectedFile] = useState(null)
  const [uploading, setUploading] = useState(false)
  const [deletingId, setDeletingId] = useState(null)

  const [question, setQuestion] = useState('')
  const [querying, setQuerying] = useState(false)
  const [queryResult, setQueryResult] = useState(null)
  const [error, setError] = useState('')

  const fetchDocuments = useCallback(async (projectId) => {
    if (!projectId) {
      setDocuments([])
      return
    }
    setLoadingDocs(true)
    setError('')
    try {
      const docs = await listProjectDocuments(projectId)
      setDocuments(docs)
    } catch (err) {
      setError(getApiErrorMessage(err))
    } finally {
      setLoadingDocs(false)
    }
  }, [])

  useEffect(() => {
    let active = true
    listProjects()
      .then((data) => {
        if (!active) return
        setProjects(data)
        if (data.length > 0) {
          const firstId = String(data[0].id)
          setSelectedProjectId(firstId)
          fetchDocuments(firstId)
        }
      })
      .catch((err) => {
        if (active) setError(getApiErrorMessage(err))
      })
    return () => {
      active = false
    }
  }, [fetchDocuments])

  const handleProjectChange = (projectId) => {
    setSelectedProjectId(projectId)
    setQueryResult(null)
    fetchDocuments(projectId)
  }

  const handleUpload = async (e) => {
    e.preventDefault()
    if (!selectedProjectId) {
      toast.error('Create or select a project first.')
      return
    }
    if (!selectedFile) {
      toast.error('Please choose a PDF, TXT, or DOCX file.')
      return
    }

    const lowerName = selectedFile.name.toLowerCase()
    if (!ALLOWED_EXTENSIONS.some((ext) => lowerName.endsWith(ext))) {
      const msg = 'Unsupported file type. Only .pdf, .txt, and .docx files are allowed.'
      setError(msg)
      toast.error(msg)
      return
    }

    setUploading(true)
    setError('')
    try {
      const res = await uploadRagDocument(selectedProjectId, selectedFile)
      toast.success(`Uploaded ${res.filename} (${res.chunks_indexed} chunks indexed).`)
      setSelectedFile(null)
      e.target.reset()
      await fetchDocuments(selectedProjectId)
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setUploading(false)
    }
  }

  const handleDelete = async (docId) => {
    setDeletingId(docId)
    setError('')
    try {
      await deleteRagDocument(docId)
      setDocuments((prev) => prev.filter((d) => d.id !== docId))
      toast.success('Document deleted from knowledge base.')
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setDeletingId(null)
    }
  }

  const handleQuery = async (e) => {
    e.preventDefault()
    if (!selectedProjectId) {
      toast.error('Select a project first.')
      return
    }
    if (question.trim().length < 2) {
      toast.error('Enter a question of at least 2 characters.')
      return
    }

    setQuerying(true)
    setError('')
    try {
      const data = await queryRagDocuments({
        project_id: Number(selectedProjectId),
        query: question.trim(),
        top_k: 4,
      })
      setQueryResult(data)
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setQuerying(false)
    }
  }

  return (
    <div className="space-y-6">
      {/* Project Selector */}
      <div className="flex flex-col justify-between gap-4 rounded-3xl border border-burgundy-200/80 bg-white p-5 shadow-xs sm:flex-row sm:items-center">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-burgundy-800 to-zinc-950 text-gold-400">
            <BookOpen className="h-5 w-5" />
          </div>
          <div>
            <h2 className="font-bodoni-bold text-xl text-zinc-950">
              RAG Knowledge{' '}
              <span className="font-brand-cursive text-2xl text-burgundy-700">Archive</span>
            </h2>
            <p className="text-xs text-zinc-500">
              ChromaDB + Hugging Face embeddings scoped strictly by project
            </p>
          </div>
        </div>

        <select
          value={selectedProjectId}
          onChange={(e) => handleProjectChange(e.target.value)}
          className="rounded-xl border border-zinc-200 bg-zinc-50 px-3.5 py-2.5 text-sm font-medium text-zinc-800 outline-none focus:border-burgundy-600 focus:bg-white"
        >
          {projects.length === 0 && <option value="">No projects available</option>}
          {projects.map((p) => (
            <option key={p.id} value={p.id}>
              {p.project_name} ({p.business_name})
            </option>
          ))}
        </select>
      </div>

      {error && (
        <div
          role="alert"
          className="flex items-start gap-2 rounded-2xl border border-burgundy-200 bg-burgundy-50 px-4 py-3 text-xs text-burgundy-900"
        >
          <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-burgundy-700" />
          <span>{error}</span>
        </div>
      )}

      <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
        {/* Upload & Documents List */}
        <div className="space-y-5 rounded-3xl border border-zinc-200/80 bg-white p-6 shadow-xs lg:col-span-5">
          <form onSubmit={handleUpload} className="space-y-3 border-b border-zinc-100 pb-5">
            <h3 className="font-bodoni-bold text-lg text-zinc-950">Upload Brand Guideline</h3>
            <p className="text-xs text-zinc-500">Supported formats: PDF, TXT, DOCX</p>

            <input
              type="file"
              accept=".pdf,.txt,.docx"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="block w-full rounded-xl border border-dashed border-burgundy-300 bg-burgundy-50/40 px-3 py-3 text-xs text-zinc-700 file:mr-3 file:rounded-lg file:border-0 file:bg-burgundy-800 file:px-3 file:py-1.5 file:text-xs file:font-semibold file:text-gold-200"
            />

            <button
              type="submit"
              disabled={uploading || !selectedProjectId}
              className="inline-flex w-full items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-4 py-2.5 text-xs font-semibold text-gold-200 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {uploading ? (
                <>
                  <Loader2 className="h-4 w-4 animate-spin text-gold-400" />
                  Uploading &amp; Indexing...
                </>
              ) : (
                <>
                  <Upload className="h-4 w-4 text-gold-400" />
                  Upload &amp; Index Document
                </>
              )}
            </button>
          </form>

          <div>
            <h3 className="font-bodoni-bold text-lg text-zinc-950">Uploaded Documents</h3>
            {loadingDocs ? (
              <div className="flex items-center gap-2 py-8 text-xs text-zinc-500">
                <Loader2 className="h-4 w-4 animate-spin text-burgundy-700" />
                Loading documents...
              </div>
            ) : documents.length === 0 ? (
              <p className="py-8 text-center text-xs text-zinc-500">
                No documents uploaded for this project yet.
              </p>
            ) : (
              <ul className="mt-3 divide-y divide-zinc-100">
                {documents.map((doc) => (
                  <li key={doc.id} className="flex items-center justify-between gap-2 py-3">
                    <div className="flex min-w-0 items-center gap-2.5">
                      <FileText className="h-4 w-4 shrink-0 text-burgundy-700" />
                      <span className="truncate text-xs font-medium text-zinc-800">
                        {doc.filename}
                      </span>
                    </div>
                    <button
                      type="button"
                      onClick={() => handleDelete(doc.id)}
                      disabled={deletingId === doc.id}
                      className="rounded-lg p-1.5 text-zinc-500 transition hover:bg-burgundy-50 hover:text-burgundy-800 disabled:opacity-50"
                      aria-label={`Delete ${doc.filename}`}
                    >
                      {deletingId === doc.id ? (
                        <Loader2 className="h-4 w-4 animate-spin" />
                      ) : (
                        <Trash2 className="h-4 w-4" />
                      )}
                    </button>
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>

        {/* RAG Question Answering */}
        <div className="space-y-5 rounded-3xl border border-gold-300/60 bg-white p-6 shadow-xs lg:col-span-7">
          <div>
            <h3 className="font-bodoni-bold text-xl text-zinc-950">
              Ask Questions About Your Brand Guidelines
            </h3>
            <p className="text-xs text-zinc-500">
              Retrieves matching document chunks from ChromaDB and answers with Groq AI
            </p>
          </div>

          <form onSubmit={handleQuery} className="flex flex-col gap-2.5 sm:flex-row">
            <input
              type="text"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
              placeholder="e.g., What primary colors and tone of voice are defined in our guidelines?"
              disabled={querying || !selectedProjectId}
              className="flex-1 rounded-xl border border-zinc-200 bg-zinc-50 px-4 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white"
            />
            <button
              type="submit"
              disabled={querying || !selectedProjectId || !question.trim()}
              className="inline-flex items-center justify-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-2.5 text-sm font-semibold text-gold-200 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
            >
              {querying ? (
                <Loader2 className="h-4 w-4 animate-spin text-gold-400" />
              ) : (
                <Search className="h-4 w-4 text-gold-400" />
              )}
              Ask RAG
            </button>
          </form>

          {!queryResult && !querying && (
            <div className="py-12 text-center text-xs text-zinc-500">
              Upload a guideline document on the left and ask a question to inspect retrieved
              chunks and grounded answers.
            </div>
          )}

          {querying && (
            <div className="flex items-center justify-center gap-2 py-12 text-sm text-zinc-600">
              <Loader2 className="h-5 w-5 animate-spin text-burgundy-700" />
              Searching ChromaDB vectors and synthesizing answer...
            </div>
          )}

          {queryResult && !querying && (
            <div className="space-y-4">
              <div className="rounded-2xl border border-burgundy-200 bg-burgundy-50/40 p-4">
                <p className="text-xs font-semibold text-burgundy-800 uppercase">Answer</p>
                <p className="mt-1.5 whitespace-pre-wrap text-sm leading-relaxed text-zinc-900">
                  {queryResult.answer}
                </p>
              </div>

              {queryResult.sources?.length > 0 && (
                <div className="space-y-2">
                  <p className="text-xs font-semibold text-zinc-600 uppercase">
                    Retrieved Chunks ({queryResult.sources.length})
                  </p>
                  {queryResult.sources.map((src, idx) => (
                    <div
                      key={`${src.document_id}-${idx}`}
                      className="rounded-xl border border-zinc-200 bg-[#fcfafb] p-3 text-xs text-zinc-700"
                    >
                      <p className="font-semibold text-burgundy-800">{src.filename}</p>
                      <p className="mt-1 leading-relaxed">{src.text}</p>
                    </div>
                  ))}
                </div>
              )}
            </div>
          )}
        </div>
      </div>
    </div>
  )
}
