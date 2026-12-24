import React from 'react'

export function HudSectionHeader({ title, subtitle, action }) {
  return (
    <div className="mb-6 flex flex-col gap-4 border-b border-[#3A434D] pb-4 lg:flex-row lg:items-end lg:justify-between">
      <div>
        <h2 className="text-2xl font-semibold tracking-tight text-[#E8F0F5]">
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
