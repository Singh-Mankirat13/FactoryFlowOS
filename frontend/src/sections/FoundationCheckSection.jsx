import React from 'react'
import { motion } from 'framer-motion'
import { useHealthCheck } from '../hooks/useHealthCheck'

export function FoundationCheckSection() {
  const { health, loading, error, refresh } = useHealthCheck()

  return (
    <motion.section
      initial={{ opacity: 0, y: 12 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35 }}
      className="hud-panel rounded p-8"
    >
      <div className="flex flex-col gap-4 border-b border-[#3A434D] pb-6 md:flex-row md:items-center md:justify-between">
        <div>
          <p className="font-mono text-xs uppercase tracking-[0.2em] text-[#BFD5E8]">
            System Telemetry Initialization
          </p>
          <h1 className="mt-2 text-2xl font-semibold tracking-tight text-[#E8F0F5]">
            Managing Every Part of Your Factory. One Intelligent OS.
          </h1>
        </div>
        <button
          type="button"
          onClick={refresh}
          className="hud-control rounded px-4 py-2 font-mono text-xs uppercase tracking-wider transition hover:border-[#BFD5E8] hover:text-[#BFD5E8]"
        >
          {loading ? 'Probing...' : 'Re-Check Telemetry'}
        </button>
      </div>

      <div className="mt-6 grid gap-4 md:grid-cols-4">
        <div className="rounded border border-[#3A434D] bg-[#15181A] p-4">
          <p className="font-mono text-[11px] uppercase text-[#8C939C]">API Service</p>
          <p className="mt-2 font-mono text-lg text-[#E8F0F5]">
            {loading ? 'Checking...' : error ? 'Offline' : health?.status?.toUpperCase()}
          </p>
        </div>
        <div className="rounded border border-[#3A434D] bg-[#15181A] p-4">
          <p className="font-mono text-[11px] uppercase text-[#8C939C]">PostgreSQL</p>
          <p className="mt-2 font-mono text-lg text-[#BFD5E8]">
            {loading ? 'Checking...' : health?.database || 'Disconnected'}
          </p>
        </div>
        <div className="rounded border border-[#3A434D] bg-[#15181A] p-4">
          <p className="font-mono text-[11px] uppercase text-[#8C939C]">pgvector Extension</p>
          <p className="mt-2 font-mono text-lg text-[#4F9A76]">
            {loading
              ? 'Checking...'
              : health?.pgvector
                ? `Enabled (v${health.pgvector_version})`
                : 'Disabled'}
          </p>
        </div>
        <div className="rounded border border-[#3A434D] bg-[#15181A] p-4">
          <p className="font-mono text-[11px] uppercase text-[#8C939C]">Environment</p>
          <p className="mt-2 font-mono text-lg text-[#E8F0F5]">
            {health?.environment || 'development'}
          </p>
        </div>
      </div>

      {error && (
        <div className="mt-4 rounded border border-[#B85C5C]/60 bg-[#B85C5C]/10 px-4 py-3 font-mono text-xs text-[#E8F0F5]">
          Connection check error: {error}
        </div>
      )}
    </motion.section>
  )
}
