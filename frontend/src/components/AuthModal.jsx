import React, { useState } from 'react'
import { HudModal } from './HudModal'
import { authApi, setStoredToken } from '../services/api'

const SEEDED_PROFILES = [
  { label: 'Owner', email: 'owner@factoryflow.io', pass: 'FactoryOwner2026!' },
  { label: 'Manager', email: 'manager@factoryflow.io', pass: 'FactoryMgr2026!' },
  { label: 'Employee', email: 'operator@factoryflow.io', pass: 'FactoryEmp2026!' },
]

export function AuthModal({ isOpen, onClose, onAuthenticated }) {
  const [mode, setMode] = useState('login')
  const [email, setEmail] = useState('')
  const [fullName, setFullName] = useState('')
  const [password, setPassword] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState('')
  const [info, setInfo] = useState('')

  const handleSubmit = async (e) => {
    e.preventDefault()
    setError('')
    setInfo('')
    setLoading(true)

    try {
      if (mode === 'register') {
        await authApi.register({ email, full_name: fullName, password })
        setInfo('Account registered with Employee role. Signing in...')
      }
      const tokenResp = await authApi.login({ email, password })
      setStoredToken(tokenResp.access_token)
      onAuthenticated(tokenResp.user)
      onClose()
    } catch (err) {
      setError(err.message || 'Authentication failed.')
    } finally {
      setLoading(false)
    }
  }

  return (
    <HudModal
      isOpen={isOpen}
      onClose={onClose}
      title={mode === 'login' ? 'Operator Sign In // JWT Auth' : 'Register Workshop Account'}
      subtitle="Role-based access enforced on FastAPI + PostgreSQL backend"
    >
      <div className="mb-4 flex gap-2">
        <button
          type="button"
          onClick={() => {
            setMode('login')
            setError('')
          }}
          className={`flex-1 rounded-[2px] border py-2 font-mono text-xs uppercase ${
            mode === 'login'
              ? 'border-[#BFD5E8] bg-[#2C3239] text-[#BFD5E8]'
              : 'border-[#3A434D] bg-[#15181A] text-[#8C939C]'
          }`}
        >
          Sign In
        </button>
        <button
          type="button"
          onClick={() => {
            setMode('register')
            setError('')
          }}
          className={`flex-1 rounded-[2px] border py-2 font-mono text-xs uppercase ${
            mode === 'register'
              ? 'border-[#BFD5E8] bg-[#2C3239] text-[#BFD5E8]'
              : 'border-[#3A434D] bg-[#15181A] text-[#8C939C]'
          }`}
        >
          Register (Employee)
        </button>
      </div>

      <form onSubmit={handleSubmit} className="space-y-3">
        {mode === 'register' && (
          <div>
            <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
              Full Name
            </label>
            <input
              type="text"
              required
              value={fullName}
              onChange={(e) => setFullName(e.target.value)}
              placeholder="e.g. Priya Nair"
              className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
            />
          </div>
        )}

        <div>
          <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
            Work Email
          </label>
          <input
            type="email"
            required
            value={email}
            onChange={(e) => setEmail(e.target.value)}
            placeholder="operator@factoryflow.io"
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
            placeholder="Min 8 chars with letters & digits"
            className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
          />
        </div>

        {error && (
          <div className="rounded-[2px] border border-[#B85C5C]/60 bg-[#B85C5C]/15 px-3 py-2 font-mono text-xs text-[#E59898]">
            {error}
          </div>
        )}
        {info && (
          <div className="rounded-[2px] border border-[#4F9A76]/50 bg-[#4F9A76]/15 px-3 py-2 font-mono text-xs text-[#8FD4B0]">
            {info}
          </div>
        )}

        <button
          type="submit"
          disabled={loading}
          className="w-full rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] py-2.5 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D] disabled:opacity-60"
        >
          {loading ? 'Authenticating...' : mode === 'login' ? 'Sign In' : 'Create Account'}
        </button>
      </form>

      {mode === 'login' && (
        <div className="mt-5 border-t border-[#3A434D] pt-4">
          <p className="mb-2 font-mono text-[10px] uppercase tracking-wider text-[#8C939C]">
            Seeded Development Accounts (Click to Autofill)
          </p>
          <div className="grid grid-cols-3 gap-2">
            {SEEDED_PROFILES.map((p) => (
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
      )}
    </HudModal>
  )
}
