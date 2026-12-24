import React, { useState } from 'react'
import { BrandEmblem, MenuIcon, CloseIcon } from './HudIcons'

export const NAV_DEPARTMENTS = [
  { id: 'dashboard', label: 'Dashboard' },
  { id: 'inventory', label: 'Inventory' },
  { id: 'suppliers', label: 'Suppliers' },
  { id: 'orders', label: 'Orders' },
  { id: 'ai-knowledge', label: 'AI Knowledge' },
  { id: 'employees', label: 'Employees' },
  { id: 'analytics', label: 'Analytics' },
]

export function Navbar({ activeId, isScrolled, health }) {
  const [mobileOpen, setMobileOpen] = useState(false)

  const handleNavigate = (id) => {
    setMobileOpen(false)
    const target = document.getElementById(id)
    if (target) {
      target.scrollIntoView({ behavior: 'smooth', block: 'start' })
    }
  }

  return (
    <header
      className={`fixed inset-x-0 top-0 z-40 transition-all duration-300 ${
        isScrolled
          ? 'border-b border-[#3A434D] bg-[#0F1115]/90 backdrop-blur-md shadow-panel'
          : 'border-b border-transparent bg-transparent'
      }`}
    >
      <div className="mx-auto flex max-w-[1440px] items-center justify-between px-4 py-3 sm:px-6">
        <button
          type="button"
          onClick={() => handleNavigate('dashboard')}
          className="flex items-center gap-3 text-left"
        >
          <BrandEmblem className="h-7 w-7" />
          <div>
            <span className="block font-mono text-xs font-semibold tracking-[0.22em] text-[#E8F0F5]">
              FACTORYFLOW OS
            </span>
            <span className="hidden font-mono text-[10px] tracking-[0.14em] text-[#8C939C] sm:block">
              AUTOMOTIVE WORKSHOP HUD
            </span>
          </div>
        </button>

        <nav className="hidden items-center gap-1 lg:flex" aria-label="Department Navigation">
          {NAV_DEPARTMENTS.map((dept) => {
            const isActive = activeId === dept.id
            return (
              <button
                key={dept.id}
                type="button"
                onClick={() => handleNavigate(dept.id)}
                className={`relative rounded-[2px] px-3 py-1.5 font-mono text-xs tracking-wider transition ${
                  isActive
                    ? 'border border-[#627383] bg-[#2C3239]/90 text-[#BFD5E8]'
                    : 'border border-transparent text-[#8C939C] hover:border-[#3A434D] hover:bg-[#1D2126]/60 hover:text-[#E8F0F5]'
                }`}
              >
                {dept.label}
              </button>
            )
          })}
        </nav>

        <div className="flex items-center gap-2.5">
          <div className="hidden items-center gap-2 rounded-[2px] border border-[#3A434D] bg-[#15181A]/90 px-2.5 py-1 font-mono text-[11px] sm:flex">
            <span
              className={`h-2 w-2 rounded-full ${
                health?.database === 'connected' ? 'bg-[#4F9A76]' : 'bg-[#C69C53]'
              }`}
            />
            <span className="text-[#8C939C]">DB:</span>
            <span className="text-[#BFD5E8]">
              {health?.database === 'connected' ? 'ONLINE' : 'CONNECTING'}
            </span>
          </div>

          <button
            type="button"
            onClick={() => setMobileOpen((prev) => !prev)}
            aria-label="Toggle navigation menu"
            className="rounded-[2px] border border-[#3A434D] bg-[#15181A]/90 p-1.5 text-[#E8F0F5] lg:hidden"
          >
            {mobileOpen ? <CloseIcon /> : <MenuIcon />}
          </button>
        </div>
      </div>

      {mobileOpen && (
        <div className="border-t border-[#3A434D] bg-[#15181A]/95 px-4 py-3 backdrop-blur-md lg:hidden">
          <div className="grid grid-cols-2 gap-2 sm:grid-cols-4">
            {NAV_DEPARTMENTS.map((dept) => {
              const isActive = activeId === dept.id
              return (
                <button
                  key={dept.id}
                  type="button"
                  onClick={() => handleNavigate(dept.id)}
                  className={`rounded-[2px] border px-3 py-2 text-left font-mono text-xs ${
                    isActive
                      ? 'border-[#BFD5E8] bg-[#2C3239] text-[#BFD5E8]'
                      : 'border-[#3A434D] bg-[#1D2126] text-[#E8F0F5]'
                  }`}
                >
                  {dept.label}
                </button>
              )
            })}
          </div>
        </div>
      )}
    </header>
  )
}
