import React, { useState } from 'react'
import { HudModal } from './HudModal'
import { authApi, setStoredToken } from '../services/api'

const ALLOWED_ACCOUNTS = [
  { label: 'Owner', email: 'owner@factoryflow.io', pass: 'FactoryOwner2026!' },
  { label: 'Manager', email: 'manager@factoryflow.io', pass: 'FactoryMgr2026!' },
]

export function AuthModal({ isOpen, onClose, onAuthenticated }) {
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setLoading(true)

    try {
      const tokenResp = await authApi.login({ email, password })
      setStoredToken(tokenResp.access_token)
      onAuthenticated(tokenResp.user)
      onClose()
    } catch (err) {
      setError(err.message || 'Sign in failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <HudModal
      isOpen={isOpen}
      onClose={onClose}
      title="Workshop Sign In"
      subtitle="Only Manager and Owner accounts can sign in"
    >
      <form onSubmit={handleSubmit} className="space-y-4">
        <div>
          <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
            Email
          </label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="owner@factoryflow.io"
            className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
          />
        </div>

        <div>
          <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
            Password
          </label>
          <input
            type="password"
            required
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            placeholder="Enter your password"
            className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
          />
        </div>

        {error && (
          <div className="rounded-[2px] border border-[#B85C5C]/60 bg-[#B85C5C]/15 px-3 py-2 font-mono text-xs text-[#E59898]">
            {error}
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] py-2.5 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D] disabled:opacity-60"
        >
          {loading ? 'Signing in...' : 'Sign In'}
        </button>
      </form>

      <div className="mt-5 border-t border-[#3A434D] pt-4">
        <p className="mb-2 font-mono text-[10px] uppercase tracking-wider text-[#8C939C]">
          Quick Fill (Manager / Owner)
        </p>
        <div className="grid grid-cols-2 gap-2">
          {ALLOWED_ACCOUNTS.map((p) => (
            <button
              key={p.label}
              type="button"
              onClick={() => {
                setEmail(p.email)
                setPassword(p.pass)
                setError('')
              }}
              className="rounded-[2px] border border-[#3A434D] bg-[#15181A] px-2.5 py-2 font-mono text-[11px] text-[#BFD5E8] hover:border-[#BFD5E8]"
            >
              {p.label}
            </button>
          ))}
        </div>
      </div>
    </HudModal>
  )
}
