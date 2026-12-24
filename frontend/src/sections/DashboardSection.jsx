import React from 'react'
import { motion } from 'framer-motion'
import workshopHero from '../assets/workshop-hero.jpg'

function formatCurrency(val) {
  return new Intl.NumberFormat('en-US', {
    style: 'currency',
    currency: 'USD',
    maximumFractionDigits: 0,
  }).format(val)
}

export function DashboardSection({
  inventory,
  suppliers,
  orders,
  financials,
  health,
  onJumpTo,
  isDevData = true,
}) {
  const totalItems = inventory.reduce((sum, item) => sum + Number(item.quantity || 0), 0)
  const lowOrCritical = inventory.filter((item) => item.quantity <= item.reorderLevel).length
  const activeSuppliers = suppliers.length
  const ordersThisMonth = orders.length

  const metrics = [
    {
      label: 'Total Inventory Units',
      value: totalItems.toLocaleString(),
      sub: `${inventory.length} active SKUs tracked`,
      accent: 'text-[#E8F0F5]',
      target: 'inventory',
    },
    {
      label: 'Low / Critical Stock',
      value: String(lowOrCritical).padStart(2, '0'),
      sub: lowOrCritical > 0 ? 'Replenishment alerts active' : 'All lines above reorder point',
      accent: lowOrCritical > 0 ? 'text-[#E59898]' : 'text-[#8FD4B0]',
      target: 'inventory',
    },
    {
      label: 'Active Suppliers',
      value: String(activeSuppliers).padStart(2, '0'),
      sub: 'Qualified OEM & raw vendors',
      accent: 'text-[#BFD5E8]',
      target: 'suppliers',
    },
    {
      label: 'Orders This Month',
      value: String(ordersThisMonth).padStart(2, '0'),
      sub: `${orders.filter((o) => o.status === 'In Production').length} active on floor`,
      accent: 'text-[#E8F0F5]',
      target: 'orders',
    },
    {
      label: 'Monthly Expenditure',
      value: formatCurrency(financials.monthlyExpenses),
      sub: 'Material & direct overhead',
      accent: 'text-[#E5C17B]',
      target: 'analytics',
    },
    {
      label: 'Available Capital',
      value: formatCurrency(financials.cashBalance),
      sub: `AR ${formatCurrency(financials.receivables)} · AP ${formatCurrency(financials.payables)}`,
      accent: 'text-[#8FD4B0]',
      target: 'orders',
    },
  ]

  return (
    <section id="dashboard" className="relative scroll-mt-16">
      {/* Hero Control-Room Banner */}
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
                INDUSTRIAL OPERATIONS OS // v0.2
              </span>
              <span className="rounded-[2px] border border-[#3A434D] bg-[#15181A]/85 px-3 py-1 font-mono text-[11px] text-[#8C939C]">
                POSTGRESQL: {health?.database === 'connected' ? 'CONNECTED' : 'STANDBY'} · PGVECTOR:{' '}
                {health?.pgvector ? `v${health.pgvector_version}` : 'PENDING'}
              </span>
              {isDevData && (
                <span className="rounded-[2px] border border-[#C69C53]/50 bg-[#15181A]/90 px-3 py-1 font-mono text-[11px] uppercase tracking-wider text-[#E5C17B]">
                  DEV DEMO DATASET ACTIVE
                </span>
              )}
            </div>

            <h1 className="text-4xl font-semibold tracking-tight text-[#E8F0F5] sm:text-5xl lg:text-6xl">
              FACTORYFLOW OS
            </h1>
            <p className="mt-3 max-w-2xl text-lg font-medium tracking-wide text-[#BFD5E8] sm:text-xl">
              Managing Every Part of Your Factory. One Intelligent OS.
            </p>
            <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[#8C939C]">
              Unified manufacturing control plane connecting workshop inventory, supplier SLAs,
              atomic production material consumption, RAG-assisted engineering manuals, workforce
              performance, and live P&amp;L analytics.
            </p>

            <div className="mt-7 flex flex-wrap gap-3">
              <button
                type="button"
                onClick={() => onJumpTo('orders')}
                className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239]/90 px-5 py-2.5 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] transition hover:bg-[#3A434D]"
              >
                Inspect Production Orders
              </button>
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

      {/* Six Executive Factory Telemetry Panels */}
      <div className="mx-auto max-w-[1440px] px-4 py-8 sm:px-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-6">
          {metrics.map((metric, index) => (
            <motion.button
              key={metric.label}
              type="button"
              onClick={() => onJumpTo(metric.target)}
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
