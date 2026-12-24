import React from 'react'
import { CloseIcon } from './HudIcons'

export function ToastBanner({ notice, onDismiss }) {
  if (!notice) return null
  const isErr = notice.type === 'error'
  return (
    <div className="fixed bottom-5 right-5 z-50 max-w-md">
      <div
        className={`flex items-start gap-3 rounded-[3px] border px-4 py-3 font-mono text-xs shadow-hud backdrop-blur-md ${
          isErr
            ? 'border-[#B85C5C] bg-[#1D1518]/95 text-[#E59898]'
            : 'border-[#4F9A76] bg-[#151D1A]/95 text-[#8FD4B0]'
        }`}
      >
        <div className="flex-1 leading-relaxed">{notice.message}</div>
        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss notification"
          className="text-current opacity-75 hover:opacity-100"
        >
          <CloseIcon className="h-3.5 w-3.5" />
        </button>
      </div>
    </div>
  )
}
