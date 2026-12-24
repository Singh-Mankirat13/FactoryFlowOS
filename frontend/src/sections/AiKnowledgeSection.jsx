import React, { useRef, useState } from 'react'
import { HudSectionHeader } from '../components/HudSectionHeader'
import { StatusBadge } from '../components/StatusBadge'
import { SendIcon, UploadIcon } from '../components/HudIcons'

export function AiKnowledgeSection({
  documents,
  chatHistory,
  onUploadDocument,
  onAskQuestion,
  isDevData = true,
}) {
  const [question, setQuestion] = useState('')
  const [accessScope, setAccessScope] = useState('All Staff')
  const [uploadNotice, setUploadNotice] = useState('')
  const fileInputRef = useRef(null)

  const handleFileSelect = (e) => {
    const file = e.target.files?.[0]
    if (!file) return
    const ext = file.name.split('.').pop()?.toUpperCase() || ''
    if (!['PDF', 'DOCX', 'TXT'].includes(ext)) {
      setUploadNotice('Unsupported format. Upload PDF, DOCX, or TXT workshop documentation.')
      return
    }
    onUploadDocument({
      filename: file.name,
      format: ext,
      sizeKb: Math.max(1, Math.round(file.size / 1024)),
      accessScope,
    })
    setUploadNotice(`Queued "${file.name}" (${ext}) for chunking & pgvector indexing.`)
    e.target.value = ''
  }

  const handleSubmitChat = (e) => {
    e.preventDefault()
    if (!question.trim()) return
    onAskQuestion(question.trim())
    setQuestion('')
  }

  return (
    <section id="ai-knowledge" className="border-t border-[#3A434D]/60 bg-[#15181A]/40">
      <div className="mx-auto max-w-[1440px] scroll-mt-16 px-4 py-14 sm:px-6">
        <HudSectionHeader
          code="DEPT // 04"
          title="AI Knowledge Centre (RAG)"
          subtitle="Workshop SOP, calibration manual, and compliance document retrieval. Strictly scoped within this section with access-controlled source citations."
          isDevData={isDevData}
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

        <div className="grid gap-6 lg:grid-cols-12">
          {/* Document Ingestion & Library */}
          <div className="space-y-4 lg:col-span-5">
            <div className="hud-panel rounded-[3px] p-5">
              <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                Document Ingestion Queue
              </h3>
              <p className="mt-1 text-xs text-[#8C939C]">
                Select role visibility before indexing into pgvector.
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
                  <option value="Owner / Admin">Scope: Owner / Admin</option>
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
                  onClick={() => fileInputRef.current?.click()}
                  className="inline-flex flex-1 items-center justify-center gap-2 rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D]"
                >
                  <UploadIcon className="h-3.5 w-3.5" />
                  Upload Manual
                </button>
              </div>

              {uploadNotice && (
                <p className="mt-3 rounded-[2px] border border-[#5B84B1]/40 bg-[#5B84B1]/10 px-3 py-2 font-mono text-[11px] text-[#BFD5E8]">
                  {uploadNotice}
                </p>
              )}
            </div>

            <div className="hud-panel rounded-[3px] p-5">
              <div className="mb-3 flex items-center justify-between">
                <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                  Indexed Document Library ({documents.length})
                </h3>
                <span className="font-mono text-[10px] text-[#8C939C]">RBAC ENFORCED</span>
              </div>

              <div className="space-y-2.5">
                {documents.map((doc) => (
                  <div
                    key={doc.id}
                    className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3"
                  >
                    <div className="flex items-start justify-between gap-2">
                      <p className="break-all font-mono text-xs text-[#E8F0F5]">{doc.filename}</p>
                      <StatusBadge
                        label={doc.status}
                        variant={doc.status === 'Indexed' ? 'healthy' : 'low'}
                      />
                    </div>
                    <div className="mt-2 flex flex-wrap items-center gap-3 font-mono text-[10px] text-[#8C939C]">
                      <span>{doc.format}</span>
                      <span>{doc.sizeKb} KB</span>
                      <span>{doc.chunks} chunks</span>
                      <span className="text-[#BFD5E8]">{doc.accessScope}</span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Dedicated RAG Assistant Panel */}
          <div className="hud-panel flex flex-col justify-between rounded-[3px] p-5 lg:col-span-7">
            <div>
              <div className="flex items-center justify-between border-b border-[#3A434D] pb-3">
                <div>
                  <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                    Engineering RAG Query Console
                  </h3>
                  <p className="mt-0.5 text-xs text-[#8C939C]">
                    Answers are grounded strictly in authorized workshop documents with source citations.
                  </p>
                </div>
                <StatusBadge label="Section Scoped" variant="info" />
              </div>

              <div className="my-4 max-h-[430px] space-y-4 overflow-y-auto pr-1">
                {chatHistory.map((msg) => (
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
                        {msg.role === 'user' ? 'OPERATOR QUERY' : 'FACTORYFLOW RAG ENGINE'}
                      </span>
                      <span>{msg.timestamp}</span>
                    </div>
                    <p className="text-sm leading-relaxed text-[#E8F0F5]">{msg.text}</p>

                    {msg.citations && msg.citations.length > 0 && (
                      <div className="mt-3 space-y-2 border-t border-[#3A434D]/70 pt-3">
                        <p className="font-mono text-[10px] uppercase tracking-wider text-[#8C939C]">
                          Retrieved Document Citations ({msg.citations.length})
                        </p>
                        {msg.citations.map((cit, idx) => (
                          <div
                            key={`${cit.document}-${idx}`}
                            className="rounded-[2px] border border-[#3A434D] bg-[#0F1115]/80 p-2.5 text-xs"
                          >
                            <div className="flex flex-wrap items-center justify-between gap-2 font-mono text-[11px]">
                              <span className="text-[#BFD5E8]">{cit.document}</span>
                              <span className="text-[#8FD4B0]">
                                {cit.chunk} · Sim {(cit.score * 100).toFixed(0)}%
                              </span>
                            </div>
                            <p className="mt-1 text-[#8C939C]">{cit.excerpt}</p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                ))}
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
                placeholder="Ask about torque specs, ECU calibration, brake QA tolerances..."
                aria-label="Ask AI Knowledge Centre"
                className="hud-control min-w-0 flex-1 rounded-[2px] px-3.5 py-2.5 text-xs placeholder:text-[#8C939C] focus:border-[#BFD5E8] focus:outline-none"
              />
              <button
                type="submit"
                className="inline-flex shrink-0 items-center justify-center gap-2 rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2.5 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D]"
              >
                <SendIcon className="h-3.5 w-3.5" />
                Query
              </button>
            </form>
          </div>
        </div>
      </div>
    </section>
  )
}
