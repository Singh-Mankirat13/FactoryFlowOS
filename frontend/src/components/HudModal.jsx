import React, { useEffect } from 'react'
import { CloseIcon } from './HudIcons'

export function HudModal({ isOpen, onClose, title, subtitle, children, maxWidth = 'max-w-xl' }) {
  useEffect(() => {
    if (!isOpen) return undefined
    const onKeyDown = (e) => {
      if (e.key === 'Escape') onClose()
    }
    window.addEventListener('keydown', onKeyDown)
    return () => window.removeEventListener('keydown', onKeyDown)
  }, [isOpen, onClose])

  if (!isOpen) return null

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-[#0F1115]/80 p-4 backdrop-blur-sm"
      role="dialog"
      aria-modal="true"
      onClick={onClose}
    >
      <div
        className={`hud-panel w-full ${maxWidth} max-h-[90vh] overflow-y-auto rounded-[4px]`}
        onClick={(e) => e.stopPropagation()}
      >
        <div className="flex items-start justify-between border-b border-[#3A434D] bg-[#15181A] px-5 py-4">
          <div>
            <h3 className="text-base font-semibold tracking-tight text-[#E8F0F5]">{title}</h3>
            {subtitle && <p className="mt-0.5 font-mono text-xs text-[#8C939C]">{subtitle}</p>}
          </div>
          <button
            type="button"
            onClick={onClose}
            aria-label="Close modal"
            className="rounded-[2px] border border-[#3A434D] bg-[#1D2126] p-1.5 text-[#8C939C] transition hover:border-[#BFD5E8] hover:text-[#E8F0F5]"
          >
            <CloseIcon />
          </button>
        </div>
        <div className="p-5">{children}</div>
      </div>
    </div>
  )
}
