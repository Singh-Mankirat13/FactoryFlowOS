import React from 'react'
import { Navbar, NAV_DEPARTMENTS } from '../components/Navbar'
import { useScrollSpy } from '../hooks/useScrollSpy'

const SECTION_IDS = NAV_DEPARTMENTS.map((d) => d.id)

export function ControlRoomLayout({ health, user, onOpenAuth, onLogout, children }) {
  const { activeId, isScrolled } = useScrollSpy(SECTION_IDS, 140)

  return (
    <div className="min-h-screen bg-[#0F1115] text-[#E8F0F5]">
      <Navbar
        activeId={activeId}
        isScrolled={isScrolled}
        health={health}
        user={user}
        onOpenAuth={onOpenAuth}
        onLogout={onLogout}
      />
      <main>{children}</main>
      <footer className="border-t border-[#3A434D] bg-[#0F1115] px-4 py-6 text-center font-mono text-[11px] text-[#8C939C]">
        FACTORYFLOW OS // AUTOMOBILE MANUFACTURING CONTROL SYSTEM // POSTGRESQL + PGVECTOR LIVE
      </footer>
    </div>
  )
}
