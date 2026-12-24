import React from 'react'
import { motion } from 'framer-motion'
import workshopHero from '../assets/workshop-hero.jpg'

function formatInr(val) {
  return new Intl.NumberFormat('en-IN', {
    style: 'currency',
    currency: 'INR',
    maximumFractionDigits: 0,
  }).format(Number(val || 0))
}

export function DashboardSection({
  user,
  loading,
  inventory,
  suppliers,
  orders,
  onJumpTo,
  onOpenAuth,
}) {
  const totalProducts = inventory.length
  const lowProducts = inventory.filter((item) => item.quantity <= item.reorder_level).length
  const totalSuppliers = suppliers.length
  const recentOrdersCount = orders.length

  const metrics = user
    ? [
        {
          label: 'Products in Stock',
          value: loading ? '...' : String(totalProducts),
          sub: 'Materials tracked',
          accent: 'text-[#E8F0F5]',
          target: 'inventory',
        },
        {
          label: 'Low-Stock Products',
          value: loading ? '...' : String(lowProducts),
          sub: lowProducts > 0 ? 'At or below minimum level' : 'All items stocked well',
          accent: lowProducts > 0 ? 'text-[#E59898]' : 'text-[#8FD4B0]',
          target: 'inventory',
        },
        {
          label: 'Suppliers',
          value: loading ? '...' : String(totalSuppliers),
          sub: 'Active material vendors',
          accent: 'text-[#BFD5E8]',
          target: 'suppliers',
        },
        {
          label: 'Orders This Week',
          value: loading ? '...' : String(recentOrdersCount),
          sub: 'Material orders',
          accent: 'text-[#E8F0F5]',
          target: 'orders',
        },
        {
          label: 'Spending This Year',
          value: loading ? '...' : formatInr(0),
          sub: 'Confirmed material purchases',
          accent: 'text-[#E5C17B]',
          target: 'analytics',
        },
      ]
    : [
        { label: 'Products in Stock', value: '—', sub: 'Sign in to view', accent: 'text-[#8C939C]', target: 'auth' },
        { label: 'Low-Stock Products', value: '—', sub: 'Sign in to view', accent: 'text-[#8C939C]', target: 'auth' },
        { label: 'Suppliers', value: '—', sub: 'Sign in to view', accent: 'text-[#8C939C]', target: 'auth' },
        { label: 'Orders This Week', value: '—', sub: 'Sign in to view', accent: 'text-[#8C939C]', target: 'auth' },
        { label: 'Spending This Year', value: '—', sub: 'Sign in to view', accent: 'text-[#8C939C]', target: 'auth' },
      ]

  return (
    <section id="dashboard" className="relative scroll-mt-16">
      <div className="relative min-h-[72vh] overflow-hidden border-b border-[#3A434D]">
        <img
          src={workshopHero}
          alt="Automobile manufacturing workshop floor"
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

        <div className="relative mx-auto flex min-h-[72vh] max-w-[1440px] flex-col justify-end px-4 pb-12 pt-28 sm:px-6 lg:pb-16">
          <motion.div
            initial={{ opacity: 0, y: 18 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ duration: 0.65, ease: [0.22, 1, 0.36, 1] }}
            className="max-w-3xl"
          >
            <h1 className="text-4xl font-semibold tracking-tight text-[#E8F0F5] sm:text-5xl lg:text-6xl">
              FACTORYFLOW OS
            </h1>
            <p className="mt-3 max-w-2xl text-lg font-medium tracking-wide text-[#BFD5E8] sm:text-xl">
              Managing Every Part of Your Factory. One Intelligent OS.
            </p>
            <p className="mt-3 max-w-2xl text-sm leading-relaxed text-[#8C939C]">
              Record materials bought from suppliers, track material used on the floor, monitor
              stock levels, and review workshop spending.
            </p>

            <div className="mt-7 flex flex-wrap gap-3">
              {!user ? (
                <button
                  type="button"
                  onClick={onOpenAuth}
                  className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239]/90 px-5 py-2.5 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] transition hover:bg-[#3A434D]"
                >
                  Sign In
                </button>
              ) : (
                <button
                  type="button"
                  onClick={() => onJumpTo('orders')}
                  className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239]/90 px-5 py-2.5 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] transition hover:bg-[#3A434D]"
                >
                  View Orders
                </button>
              )}
              <button
                type="button"
                onClick={() => onJumpTo('inventory')}
                className="rounded-[2px] border border-[#4F5964] bg-[#15181A]/85 px-5 py-2.5 font-mono text-xs uppercase tracking-wider text-[#BFD5E8] transition hover:border-[#BFD5E8]"
              >
                Check Inventory
              </button>
            </div>
          </motion.div>
        </div>
      </div>

      <div className="mx-auto max-w-[1440px] px-4 py-8 sm:px-6">
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-5">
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
