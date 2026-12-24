import React from 'react'
import { motion } from 'framer-motion'
import workshopHero from '../assets/workshop-hero.jpg'

function formatCurrency(val) {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(Number(val || 0))
}

export function DashboardSection({
  user,
  loading,
  inventory,
  suppliers,
  orders,
  financials,
  health,
  onJumpTo,
  onOpenAuth,
}) {
  const totalItems = inventory.reduce((sum, item) => sum + Number(item.quantity || 0), 0)
  const lowOrCritical = inventory.filter((item) => item.stock_status !== 'Healthy').length
  const activeSuppliers = suppliers.length
  const ordersCount = orders.length

  const metrics = user
    ? [
        {
          label: 'Total Inventory Units',
          value: loading ? '...' : totalItems.toLocaleString(),
          sub: `${inventory.length} active SKUs in PostgreSQL`,
          accent: 'text-[#E8F0F5]',
          target: 'inventory',
        },
        {
          label: 'Low / Critical Stock',
          value: loading ? '...' : String(lowOrCritical).padStart(2, '0'),
          sub: lowOrCritical > 0 ? 'Replenishment alerts active' : 'All SKUs above reorder point',
          accent: lowOrCritical > 0 ? 'text-[#E59898]' : 'text-[#8FD4B0]',
          target: 'inventory',
        },
        {
          label: 'Active Suppliers',
          value: loading ? '...' : String(activeSuppliers).padStart(2, '0'),
          sub: 'Qualified OEM & raw vendors',
          accent: 'text-[#BFD5E8]',
          target: 'suppliers',
        },
        {
          label: 'Production Orders',
          value: loading ? '...' : String(ordersCount).padStart(2, '0'),
          sub: `${financials?.active_production_orders || 0} active on floor`,
          accent: 'text-[#E8F0F5]',
          target: 'orders',
        },
        {
          label: 'Total Expenditure',
          value: loading ? '...' : formatCurrency(financials?.expenses),
          sub: 'Materials & production overhead',
          accent: 'text-[#E5C17B]',
          target: 'orders',
        },
        {
          label: 'Available Capital',
          value: loading ? '...' : formatCurrency(financials?.cash_balance),
          sub: `AR ${formatCurrency(financials?.receivables)} · AP ${formatCurrency(financials?.payables)}`,
          accent: 'text-[#8FD4B0]',
          target: 'orders',
        },
      ]
    : [
        { label: 'Total Inventory Units', value: 'LOCKED', sub: 'Sign in for live telemetry', accent: 'text-[#8C939C]', target: 'auth' },
        { label: 'Low / Critical Stock', value: 'LOCKED', sub: 'Sign in for live telemetry', accent: 'text-[#8C939C]', target: 'auth' },
        { label: 'Active Suppliers', value: 'LOCKED', sub: 'Sign in for live telemetry', accent: 'text-[#8C939C]', target: 'auth' },
        { label: 'Production Orders', value: 'LOCKED', sub: 'Sign in for live telemetry', accent: 'text-[#8C939C]', target: 'auth' },
        { label: 'Total Expenditure', value: 'LOCKED', sub: 'Sign in for live telemetry', accent: 'text-[#8C939C]', target: 'auth' },
        { label: 'Available Capital', value: 'LOCKED', sub: 'Sign in for live telemetry', accent: 'text-[#8C939C]', target: 'auth' },
      ]

  return (
    <section id="dashboard" className="relative scroll-mt-16">
      <div className="relative min-h-[76vh] overflow-hidden border-b border-[#3A434D]">
        <img
          src={workshopHero}
          alt="Automated automobile manufacturing assembly floor"
          className="absolute inset-0 h-full w-full object-cover object-center opacity-55"
        />
        <div
          className="absolute inset-0"
          style={{
            background:
              'linear-gradient(180deg, rgba(15,17,21,0.72) 0%, rgba(15,17,21,0.52) 45%, rgba(15,17,21,0.96) 100%)',
          }}
        />
        <div
          className="pointer-events-none absolute inset-0 opacity-25"
          style={{
            backgroundImage:
              'linear-gradient(to right, rgba(191,213,232,0.08) 1px, transparent 1px), linear-gradient(to bottom, rgba(191,213,232,0.08) 1px, transparent 1px)',
            backgroundSize: '64px 64px',
          }}
        />

        <div className="relative mx-auto flex min-h-[76vh] max-w-[1440px] flex-col justify-end px-4 pb-12 pt-28 sm:px-6 lg:pb-16">
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}
            className="max-w-4xl"
          >
            <div className="mb-4 flex flex-wrap items-center gap-3">
              <span className="rounded-[2px] border border-[#4F5964] bg-[#15181A]/85 px-3 py-1 font-mono text-[11px] uppercase tracking-[0.22em] text-[#BFD5E8]">
                INDUSTRIAL OPERATIONS OS // LIVE
              </span>
              <span className="rounded-[2px] border border-[#3A434D] bg-[#15181A]/85 px-3 py-1 font-mono text-[11px] text-[#8C939C]">
                POSTGRESQL: {health?.database === 'connected' ? 'CONNECTED' : 'STANDBY'} · PGVECTOR:{' '}
                {health?.pgvector ? `v${health.pgvector_version}` : 'PENDING'}
              </span>
              <span
                className={`rounded-[2px] border px-3 py-1 font-mono text-[11px] uppercase tracking-wider ${
                  user
                    ? 'border-[#4F9A76]/50 bg-[#15181A]/90 text-[#8FD4B0]'
                    : 'border-[#C69C53]/50 bg-[#15181A]/90 text-[#E5C17B]'
                }`}
              >
                {user ? `SESSION: ${user.full_name} (${user.role})` : 'AUTH GATE: SIGN IN REQUIRED'}
              </span>
            </div>

            <h1 className="text-4xl font-semibold tracking-tight text-[#E8F0F5] sm:text-5xl lg:text-6xl">
              FACTORYFLOW OS
            </h1>
            <p className="mt-3 max-w-2xl text-lg font-medium tracking-wide text-[#BFD5E8] sm:text-xl">
              Managing Every Part of Your Factory. One Intelligent OS.
            </p>
            <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[#8C939C]">
              Unified manufacturing control plane backed by PostgreSQL 17 &amp; pgvector: real-time
              inventory auditing, supplier comparisons, atomic order material consumption,
              access-controlled RAG engineering manuals, and workforce performance.
            </p>

            <div className="mt-7 flex flex-wrap gap-3">
              {!user ? (
                <button
                  type="button"
                  onClick={onOpenAuth}
                  className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239]/90 px-5 py-2.5 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] transition hover:bg-[#3A434D]"
                >
                  Sign In to Control Room
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => onJumpTo('orders')}
                  className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239]/90 px-5 py-2.5 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] transition hover:bg-[#3A434D]"
                >
                  Inspect Production Orders
                </button>
              )}
              <button
                type="button"
                onClick={() => onJumpTo('inventory')}
                className="rounded-[2px] border border-[#4F5964] bg-[#15181A]/85 px-5 py-2.5 font-mono text-xs uppercase tracking-wider text-[#BFD5E8] transition hover:border-[#BFD5E8]"
              >
                Stock Control Bay
              </button>
              <button
                type="button"
                onClick={() => onJumpTo('ai-knowledge')}
                className="rounded-[2px] border border-[#3A434D] bg-[#15181A]/85 px-5 py-2.5 font-mono text-xs uppercase tracking-wider text-[#8C939C] transition hover:border-[#627383] hover:text-[#E8F0F5]"
              >
                Open AI Knowledge Centre
              </button>
            </div>
          </motion.div>
        </div>
      </div>

      <div className="mx-auto max-w-[1440px] px-4 py-8 sm:px-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          {metrics.map((metric, index) => (
            <motion.button
              key={metric.label}
              type="button"
              onClick={() => (metric.target === 'auth' ? onOpenAuth() : onJumpTo(metric.target))}
              initial={{ opacity: 0, y: 12 }}
              whileInView={{ opacity: 1, y: 0 }}
              viewport={{ once: true, amount: 0.2 }}
              transition={{ duration: 0.3, delay: index * 0.04 }}
              className="hud-panel group rounded-[3px] p-4 text-left transition hover:border-[#627383]"
            >
              <p className="font-mono text-[10px] uppercase tracking-[0.16em] text-[#8C939C]">
                {metric.label}
              </p>
              <p className={`mt-2 font-mono text-2xl font-semibold tracking-tight ${metric.accent}`}>
                {metric.value}
              </p>
              <p className="mt-1.5 text-xs text-[#8C939C] group-hover:text-[#BFD5E8]">
                {metric.sub}
              </p>
            </motion.button>
          ))}
        </div>
      </div>
    </section>
  )
}
