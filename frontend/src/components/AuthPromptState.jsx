import React from 'react'

export function AuthPromptState({ department, onOpenAuth }) {
  return (
    <div className="hud-panel flex flex-col items-start justify-between gap-4 rounded-[3px] p-6 sm:flex-row sm:items-center">
      <div>
        <p className="font-mono text-xs uppercase tracking-wider text-[#BFD5E8]">
          AUTHENTICATION REQUIRED // {department}
        </p>
        <p className="mt-1 text-sm text-[#8C939C]">
          Sign in with your FactoryFlow OS operator account to inspect and manage live PostgreSQL records.
        </p>
      </div>
      <button
        type="button"
        onClick={onOpenAuth}
        className="shrink-0 rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D]"
      >
        Sign In / Register
      </button>
    </div>
  )
}
