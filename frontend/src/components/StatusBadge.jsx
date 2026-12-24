import React from 'react'

const VARIANT_STYLES = {
  healthy: 'border-[#4F9A76]/50 bg-[#4F9A76]/12 text-[#8FD4B0]',
  low: 'border-[#C69C53]/50 bg-[#C69C53]/12 text-[#E5C17B]',
  critical: 'border-[#B85C5C]/60 bg-[#B85C5C]/15 text-[#E59898]',
  info: 'border-[#5B84B1]/50 bg-[#5B84B1]/15 text-[#BFD5E8]',
  neutral: 'border-[#4F5964] bg-[#2C3239]/70 text-[#E8F0F5]',
}

export function StatusBadge({ label, variant = 'neutral' }) {
  const style = VARIANT_STYLES[variant] || VARIANT_STYLES.neutral
  return (
    <span
      className={`inline-flex items-center gap-1.5 rounded-[2px] border px-2 py-0.5 font-mono text-[11px] uppercase tracking-wider ${style}`}
    >
      <span className="h-1.5 w-1.5 rounded-full bg-current" />
      {label}
    </span>
  )
}
