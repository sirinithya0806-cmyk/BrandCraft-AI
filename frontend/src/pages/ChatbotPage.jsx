import { useEffect, useState } from 'react'
import toast from 'react-hot-toast'
import { Bot, Send, Loader2, AlertCircle, BookOpen, Trash2 } from 'lucide-react'
import { getApiErrorMessage, listProjects, sendChatMessage } from '../services/api'

export default function ChatbotPage() {
  const [projects, setProjects] = useState([])
  const [selectedProjectId, setSelectedProjectId] = useState('')
  const [language, setLanguage] = useState('en')
  const [input, setInput] = useState('')
  const [messages, setMessages] = useState([])
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    listProjects()
      .then((data) => {
        if (active) setProjects(data)
      })
      .catch(() => {})
    return () => {
      active = false
    }
  }, [])

  const handleSend = async (e) => {
    e.preventDefault()
    const trimmed = input.trim()
    if (!trimmed) return

    const userMsg = { role: 'user', content: trimmed }
    const historyForApi = messages.map(({ role, content }) => ({ role, content }))

    setMessages((prev) => [...prev, userMsg])
    setInput('')
    setLoading(true)
    setError('')

    try {
      const data = await sendChatMessage({
        message: trimmed,
        project_id: selectedProjectId ? Number(selectedProjectId) : null,
        language,
        conversation_history: historyForApi,
      })
      setMessages((prev) => [
        ...prev,
        {
          role: 'assistant',
          content: data.response,
          rag_used: data.rag_used,
          retrieved_sources: data.retrieved_sources || [],
        },
      ])
    } catch (err) {
      const msg = getApiErrorMessage(err)
      setError(msg)
      toast.error(msg)
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="flex flex-col gap-5">
      {/* Header & Project Context Bar */}
      <div className="flex flex-col justify-between gap-4 rounded-3xl border border-burgundy-200/80 bg-white p-5 shadow-xs sm:flex-row sm:items-center">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-xl bg-gradient-to-br from-burgundy-800 to-zinc-950 text-gold-400">
            <Bot className="h-5 w-5" />
          </div>
          <div>
            <h2 className="font-bodoni-bold text-xl text-zinc-950">
              BrandCraft AI{' '}
              <span className="font-brand-cursive text-2xl text-burgundy-700">Oracle</span>
            </h2>
            <p className="text-xs text-zinc-500">
              Ask about brand identity, logo concepts, positioning &amp; marketing strategy
            </p>
          </div>
        </div>

        <div className="flex flex-wrap items-center gap-2.5">
          <select
            value={language}
            onChange={(e) => setLanguage(e.target.value)}
            aria-label="Response language"
            className="rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-xs font-medium text-zinc-800 outline-none focus:border-burgundy-600 focus:bg-white"
          >
            <option value="en">English (en)</option>
            <option value="te">Telugu (te)</option>
            <option value="hi">Hindi (hi)</option>
          </select>

          <select
            value={selectedProjectId}
            onChange={(e) => setSelectedProjectId(e.target.value)}
            aria-label="Select project context"
            className="rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-xs font-medium text-zinc-800 outline-none focus:border-burgundy-600 focus:bg-white"
          >
            <option value="">General Branding Mode (No Project)</option>
            {projects.map((p) => (
              <option key={p.id} value={p.id}>
                Project Context: {p.project_name} ({p.business_name})
              </option>
            ))}
          </select>

          {messages.length > 0 && (
            <button
              type="button"
              onClick={() => {
                setMessages([])
                setError('')
              }}
              className="inline-flex items-center gap-1 rounded-xl border border-zinc-200 bg-zinc-50 px-3 py-2 text-xs font-semibold text-zinc-700 hover:border-burgundy-300 hover:text-burgundy-800"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Clear Chat
            </button>
          )}
        </div>
      </div>

      {/* Conversation Container */}
      <div className="flex min-h-[440px] flex-col justify-between rounded-3xl border border-gold-300/60 bg-white p-5 shadow-xs">
        <div className="flex-1 space-y-4 overflow-y-auto pr-1">
          {messages.length === 0 && (
            <div className="flex flex-col items-center justify-center py-16 text-center">
              <div className="flex h-14 w-14 items-center justify-center rounded-2xl bg-burgundy-50 text-burgundy-700">
                <Bot className="h-7 w-7" />
              </div>
              <p className="mt-4 font-bodoni-bold text-lg text-zinc-900">
                Start a Branding Conversation
              </p>
              <p className="mt-1 max-w-md text-xs text-zinc-500">
                Select a project above to automatically ground responses in your business profile
                and uploaded RAG guideline documents.
              </p>
            </div>
          )}

          {messages.map((msg, index) => (
            <div
              key={`${msg.role}-${index}`}
              className={`flex ${msg.role === 'user' ? 'justify-end' : 'justify-start'}`}
            >
              <div
                className={`max-w-2xl rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                  msg.role === 'user'
                    ? 'bg-gradient-to-r from-burgundy-800 to-zinc-950 text-gold-100'
                    : 'border border-zinc-200 bg-[#fcfafb] text-zinc-800'
                }`}
              >
                <p className="whitespace-pre-wrap">{msg.content}</p>
                {msg.rag_used && msg.retrieved_sources?.length > 0 && (
                  <div className="mt-2.5 flex flex-wrap items-center gap-1.5 border-t border-zinc-200 pt-2 text-[11px] text-burgundy-800">
                    <BookOpen className="h-3.5 w-3.5" />
                    <span>RAG Sources: {msg.retrieved_sources.join(', ')}</span>
                  </div>
                )}
              </div>
            </div>
          ))}

          {loading && (
            <div className="flex justify-start">
              <div className="inline-flex items-center gap-2 rounded-2xl border border-zinc-200 bg-[#fcfafb] px-4 py-3 text-xs font-medium text-zinc-600">
                <Loader2 className="h-4 w-4 animate-spin text-burgundy-700" />
                BrandCraft AI is thinking...
              </div>
            </div>
          )}
        </div>

        {error && (
          <div
            role="alert"
            className="mt-4 flex items-start gap-2 rounded-xl border border-burgundy-200 bg-burgundy-50 px-3.5 py-2.5 text-xs text-burgundy-900"
          >
            <AlertCircle className="mt-0.5 h-4 w-4 shrink-0 text-burgundy-700" />
            <span>{error}</span>
          </div>
        )}

        <form onSubmit={handleSend} className="mt-4 flex gap-2.5 border-t border-zinc-100 pt-4">
          <input
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about logo direction, brand tone, or campaign strategy..."
            disabled={loading}
            className="flex-1 rounded-xl border border-zinc-200 bg-zinc-50 px-4 py-2.5 text-sm outline-none focus:border-burgundy-600 focus:bg-white disabled:opacity-60"
          />
          <button
            type="submit"
            disabled={loading || !input.trim()}
            className="inline-flex items-center gap-2 rounded-xl bg-gradient-to-r from-burgundy-800 to-zinc-950 px-5 py-2.5 text-sm font-semibold text-gold-200 transition hover:brightness-110 disabled:cursor-not-allowed disabled:opacity-60"
          >
            <Send className="h-4 w-4 text-gold-400" />
            Send
          </button>
        </form>
      </div>
    </div>
  )
}
