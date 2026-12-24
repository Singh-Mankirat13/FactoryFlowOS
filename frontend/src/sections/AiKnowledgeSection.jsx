import React, { useRef, useState } from 'react'
import { HudSectionHeader } from '../components/HudSectionHeader'
import { StatusBadge } from '../components/StatusBadge'
import { AuthPromptState } from '../components/AuthPromptState'
import { SendIcon, UploadIcon } from '../components/HudIcons'
import { knowledgeApi } from '../services/api'

export function AiKnowledgeSection({
  user,
  documents,
  loading,
  error,
  onRefresh,
  onNotify,
  onOpenAuth,
}) {
  const [question, setQuestion] = useState('')
  const [accessScope, setAccessScope] = useState('All Staff')
  const [uploading, setUploading] = useState(false)
  const [querying, setQuerying] = useState(false)
  const [chatHistory, setChatHistory] = useState([])
  const fileInputRef = useRef(null)

  const canUpload = user && ['Owner', 'Administrator', 'Manager'].includes(user.role)
  const isAdmin = user && ['Owner', 'Administrator'].includes(user.role)

  const handleFileSelect = async (e) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    setUploading(true)
    try {
      const created = await knowledgeApi.uploadDocument(file, accessScope)
      onNotify(
        'success',
        `Indexed "${created.filename}" into ${created.chunk_count} pgvector chunks.`,
      )
      await onRefresh()
    } catch (err) {
      onNotify('error', err.message || 'Document ingestion failed.')
    } finally {
      setUploading(false)
    }
  }

  const handleDeleteDoc = async (doc) => {
    try {
      await knowledgeApi.deleteDocument(doc.id)
      onNotify('success', `Removed "${doc.filename}" and vector chunks.`)
      await onRefresh()
    } catch (err) {
      onNotify('error', err.message || 'Failed to remove document.')
    }
  }

  const handleSubmitChat = async (e) => {
    e.preventDefault()
    const trimmed = question.trim()
    if (!trimmed) return
    setQuestion('')
    setChatHistory((prev) => [
      ...prev,
      {
        id: `u-${Date.now()}`,
        role: 'user',
        text: trimmed,
        timestamp: new Date().toLocaleTimeString(),
      },
    ])
    setQuerying(true)
    try {
      const res = await knowledgeApi.query(trimmed, 4)
      setChatHistory((prev) => [
        ...prev,
        {
          id: `a-${Date.now()}`,
          role: 'assistant',
          text: res.answer,
          mode: res.generation_mode,
          citations: res.citations,
          timestamp: new Date().toLocaleTimeString(),
        },
      ])
    } catch (err) {
      onNotify('error', err.message || 'RAG query failed.')
    } finally {
      setQuerying(false)
    }
  }

  return (
    <section id="ai-knowledge" className="border-t border-[#3A434D]/60 bg-[#15181A]/40">
      <div className="mx-auto max-w-[1440px] scroll-mt-16 px-4 py-14 sm:px-6">
        <HudSectionHeader
          code="DEPT // 04"
          title="AI Knowledge Centre (RAG)"
          subtitle="Workshop SOP, calibration manual, and compliance document retrieval backed by pgvector with strict RBAC document scoping."
          badgeText={user ? 'PGVECTOR LIVE' : undefined}
          action={
            <div className="flex items-center gap-2 font-mono text-[11px] text-[#8C939C]">
              <span className="rounded-[2px] border border-[#3A434D] bg-[#15181A] px-2 py-1 text-[#BFD5E8]">
                PDF
              </span>
              <span className="rounded-[2px] border border-[#3A434D] bg-[#15181A] px-2 py-1 text-[#BFD5E8]">
                DOCX
              </span>
              <span className="rounded-[2px] border border-[#3A434D] bg-[#15181A] px-2 py-1 text-[#BFD5E8]">
                TXT
              </span>
              <span>MAX 15MB</span>
            </div>
          }
        />

        {!user ? (
          <AuthPromptState department="AI KNOWLEDGE CENTRE" onOpenAuth={onOpenAuth} />
        ) : error ? (
          <div className="rounded-[3px] border border-[#B85C5C]/60 bg-[#B85C5C]/10 p-5 font-mono text-xs text-[#E59898]">
            Error loading RAG knowledge library: {error}
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="space-y-4 lg:col-span-5">
              {canUpload && (
                <div className="hud-panel rounded-[3px] p-5">
                  <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                    Document Ingestion Queue
                  </h3>
                  <p className="mt-1 text-xs text-[#8C939C]">
                    Upload PDF, DOCX, or TXT manuals with explicit RBAC visibility scope.
                  </p>

                  <div className="mt-3 flex flex-col gap-3 sm:flex-row">
                    <select
                      value={accessScope}
                      onChange={(e) => setAccessScope(e.target.value)}
                      aria-label="Document access scope"
                      className="hud-control rounded-[2px] px-3 py-2 font-mono text-xs"
                    >
                      <option value="All Staff">Scope: All Staff</option>
                      <option value="Managers+">Scope: Managers+</option>
                      {isAdmin && <option value="Owner / Admin">Scope: Owner / Admin</option>}
                    </select>

                    <input
                      ref={fileInputRef}
                      type="file"
                      accept=".pdf,.docx,.txt"
                      onChange={handleFileSelect}
                      className="hidden"
                    />
                    <button
                      type="button"
                      disabled={uploading}
                      onClick={() => fileInputRef.current?.click()}
                      className="inline-flex flex-1 items-center justify-center gap-2 rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D] disabled:opacity-60"
                    >
                      <UploadIcon className="h-3.5 w-3.5" />
                      {uploading ? 'Indexing...' : 'Upload Manual'}
                    </button>
                  </div>
                </div>
              )}

              <div className="hud-panel rounded-[3px] p-5">
                <div className="mb-3 flex items-center justify-between">
                  <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                    Authorized Library ({documents.length})
                  </h3>
                  <span className="font-mono text-[10px] text-[#8C939C]">
                    ROLE: {user.role.toUpperCase()}
                  </span>
                </div>

                {loading ? (
                  <p className="font-mono text-xs text-[#8C939C]">Loading indexed manuals...</p>
                ) : documents.length === 0 ? (
                  <p className="font-mono text-xs text-[#8C939C]">
                    No documents available for your access level yet.
                  </p>
                ) : (
                  <div className="space-y-2.5">
                    {documents.map((doc) => (
                      <div
                        key={doc.id}
                        className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3"
                      >
                        <div className="flex items-start justify-between gap-2">
                          <p className="break-all font-mono text-xs text-[#E8F0F5]">
                            {doc.filename}
                          </p>
                          <div className="flex items-center gap-1.5">
                            <StatusBadge
                              label={doc.status}
                              variant={doc.status === 'Indexed' ? 'healthy' : 'low'}
                            />
                            {(isAdmin || (canUpload && doc.uploaded_by_user_id === user.id)) && (
                              <button
                                type="button"
                                onClick={() => handleDeleteDoc(doc)}
                                className="rounded-[2px] border border-[#B85C5C]/40 px-1.5 py-0.5 font-mono text-[10px] text-[#E59898] hover:border-[#B85C5C]"
                              >
                                Del
                              </button>
                            )}
                          </div>
                        </div>
                        <div className="mt-2 flex flex-wrap items-center gap-3 font-mono text-[10px] text-[#8C939C]">
                          <span>{doc.file_format}</span>
                          <span>{Math.max(1, Math.round(doc.file_size_bytes / 1024))} KB</span>
                          <span>{doc.chunk_count} chunks</span>
                          <span className="text-[#BFD5E8]">{doc.access_scope}</span>
                        </div>
                      </div>
                    ))}
                  </div>
                )}
              </div>
            </div>

            <div className="hud-panel flex flex-col justify-between rounded-[3px] p-5 lg:col-span-7">
              <div>
                <div className="flex items-center justify-between border-b border-[#3A434D] pb-3">
                  <div>
                    <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                      Engineering RAG Query Console
                    </h3>
                    <p className="mt-0.5 text-xs text-[#8C939C]">
                      Queries pgvector embeddings filtered strictly by your RBAC permissions.
                    </p>
                  </div>
                  <StatusBadge label="Section Scoped" variant="info" />
                </div>

                <div className="my-4 max-h-[430px] space-y-4 overflow-y-auto pr-1">
                  {chatHistory.length === 0 ? (
                    <div className="rounded-[3px] border border-[#3A434D] bg-[#15181A] p-5 font-mono text-xs text-[#8C939C]">
                      Ask a question about workshop SOPs, weld gas specs, torque tolerances, or
                      uploaded engineering manuals (e.g., "What shielding gas and clamp torque apply
                      to robotic chassis welding?").
                    </div>
                  ) : (
                    chatHistory.map((msg) => (
                      <div
                        key={msg.id}
                        className={`rounded-[3px] border p-4 ${
                          msg.role === 'user'
                            ? 'ml-6 border-[#4F5964] bg-[#2C3239]/55'
                            : 'mr-4 border-[#3A434D] bg-[#15181A]'
                        }`}
                      >
                        <div className="mb-1.5 flex items-center justify-between font-mono text-[10px] uppercase text-[#8C939C]">
                          <span className="text-[#BFD5E8]">
                            {msg.role === 'user'
                              ? 'OPERATOR QUERY'
                              : `RAG ENGINE (${msg.mode || 'pgvector'})`}
                          </span>
                          <span>{msg.timestamp}</span>
                        </div>
                        <p className="whitespace-pre-line text-sm leading-relaxed text-[#E8F0F5]">
                          {msg.text}
                        </p>

                        {msg.citations && msg.citations.length > 0 && (
                          <div className="mt-3 space-y-2 border-t border-[#3A434D]/70 pt-3">
                            <p className="font-mono text-[10px] uppercase tracking-wider text-[#8C939C]">
                              Retrieved Document Citations ({msg.citations.length})
                            </p>
                            {msg.citations.map((cit, idx) => (
                              <div
                                key={`${cit.document_id}-${cit.chunk_index}-${idx}`}
                                className="rounded-[2px] border border-[#3A434D] bg-[#0F1115]/80 p-2.5 text-xs"
                              >
                                <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px]">
                                  <span className="text-[#BFD5E8]">{cit.filename}</span>
                                  <span className="text-[#8FD4B0]">
                                    {cit.section_label} · Sim {(cit.similarity * 100).toFixed(0)}%
                                  </span>
                                </div>
                                <p className="mt-1 text-[#8C939C]">{cit.excerpt}</p>
                              </div>
                            ))}
                          </div>
                        )}
                      </div>
                    ))
                  )}
                </div>
              </div>

              <form
                onSubmit={handleSubmitChat}
                className="flex flex-col gap-2.5 border-t border-[#3A434D] pt-4 sm:flex-row"
              >
                <input
                  type="text"
                  value={question}
                  onChange={(e) => setQuestion(e.target.value)}
                  placeholder="Ask about torque specs, shielding gas, calibration manuals..."
                  aria-label="Ask AI Knowledge Centre"
                  className="hud-control min-w-0 flex-1 rounded-[2px] px-3.5 py-2.5 text-xs placeholder:text-[#8C939C] focus:border-[#BFD5E8] focus:outline-none"
                />
                <button
                  type="submit"
                  disabled={querying}
                  className="inline-flex shrink-0 items-center justify-center gap-2 rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2.5 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D] disabled:opacity-60"
                >
                  <SendIcon className="h-3.5 w-3.5" />
                  {querying ? 'Searching...' : 'Query'}
                </button>
              </form>
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
