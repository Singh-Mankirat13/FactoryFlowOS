import React from 'react'
import { BrandEmblem } from '../components/HudIcons'

export function ControlRoomLayout({ children }) {
  return (
    <div className="min-h-screen bg-[#0F1115] text-[#E8F0F5]">
      <header className="sticky top-0 z-40 border-b border-[#3A434D] bg-[#15181A]/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-7xl items-center justify-between px-6 py-3.5">
          <div className="flex items-center gap-3">
            <BrandEmblem />
            <div>
              <p className="text-xs font-semibold tracking-[0.22em] text-[#BFD5E8]">
                FACTORYFLOW OS
              </p>
              <p className="text-[11px] text-[#8C939C]">
                AUTOMOBILE MANUFACTURING CONTROL SYSTEM
              </p>
            </div>
          </div>
          <span className="rounded border border-[#3A434D] bg-[#1D2126] px-2.5 py-1 font-mono text-xs text-[#BFD5E8]">
            PHASE 1 // FOUNDATION
          </span>
        </div>
      </header>
      <main className="mx-auto max-w-7xl px-6 py-12">{children}</main>
    </div>
  )
}
