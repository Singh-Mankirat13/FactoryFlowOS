import React from 'react'

export function HudSectionHeader({
  code,
  title,
  subtitle,
  action,
  isDevData = true,
}) {
  return (
    <div className="mb-6 flex flex-col gap-4 border-b border-[#3A434D] pb-4 lg:flex-row lg:items-end lg:justify-between">
      <div>
        <div className="flex flex-wrap items-center gap-2.5">
          <span className="font-mono text-[11px] tracking-[0.22em] text-[#BFD5E8]">
            {code}
          </span>
          {isDevData && (
            <span className="rounded-[2px] border border-[#C69C53]/40 bg-[#C69C53]/10 px-2 py-0.5 font-mono text-[10px] uppercase tracking-wider text-[#E5C17B]">
              DEV DEMO DATASET // PRE-INTEGRATION
            </span>
          )}
        </div>
        <h2 className="mt-1.5 text-2xl font-semibold tracking-tight text-[#E8F0F5]">
          {title}
        </h2>
        {subtitle && (
          <p className="mt-1 max-w-2xl text-sm text-[#8C939C]">{subtitle}</p>
        )}
      </div>
      {action && <div className="flex flex-wrap items-center gap-2.5">{action}</div>}
    </div>
  )
}
