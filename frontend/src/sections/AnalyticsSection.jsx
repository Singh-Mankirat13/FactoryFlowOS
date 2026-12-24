import React from 'react'
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { HudSectionHeader } from '../components/HudSectionHeader'
import { AuthPromptState } from '../components/AuthPromptState'

const TOOLTIP_STYLE = {
  backgroundColor: '#15181A',
  border: '1px solid #3A434D',
  color: '#E8F0F5',
  fontSize: '12px',
}

function EmptyChartBox({ message }) {
  return (
    <div className="flex h-64 items-center justify-center rounded-[2px] border border-[#3A434D] bg-[#15181A] px-4 text-center font-mono text-xs text-[#8C939C]">
      {message}
    </div>
  )
}

export function AnalyticsSection({ user, analytics, loading, error, onOpenAuth }) {
  const finData = (analytics?.financial_trends || []).map((p) => ({
    month: p.month,
    expenditure: Number(p.expenditure),
  }))

  const prodData = (analytics?.production_and_orders || []).map((p) => ({
    month: p.month,
    ordersTotal: Number(p.orders_total),
  }))

  return (
    <section id="analytics" className="border-t border-[#3A434D]/60 bg-[#15181A]/40">
      <div className="mx-auto max-w-[1440px] scroll-mt-16 px-4 py-14 sm:px-6">
        <HudSectionHeader
          title="Analytics"
          subtitle="Track confirmed material spending by year, category, and weekly order counts."
        />

        {!user ? (
          <AuthPromptState sectionName="analytics" onOpenAuth={onOpenAuth} />
        ) : error ? (
          <div className="hud-panel rounded-[3px] p-6 font-mono text-xs text-[#E5C17B]">
            {error}
          </div>
        ) : loading && !analytics ? (
          <div className="hud-panel rounded-[3px] p-6 font-mono text-xs text-[#8C939C]">
            Loading analytics...
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="hud-panel rounded-[3px] p-5">
              <h3 className="mb-4 font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                Spending Overview (₹)
              </h3>
              {finData.length === 0 ? (
                <EmptyChartBox message="No confirmed material orders yet." />
              ) : (
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={finData}>
                      <CartesianGrid stroke="#3A434D" strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="month" stroke="#8C939C" tick={{ fontSize: 11 }} />
                      <YAxis stroke="#8C939C" tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={TOOLTIP_STYLE} />
                      <Bar dataKey="expenditure" name="Spending (₹)" fill="#C69C53" radius={[2, 2, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="hud-panel rounded-[3px] p-5">
              <h3 className="mb-4 font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                Order Activity
              </h3>
              {prodData.length === 0 ? (
                <EmptyChartBox message="No confirmed orders recorded yet." />
              ) : (
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={prodData}>
                      <CartesianGrid stroke="#3A434D" strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="month" stroke="#8C939C" tick={{ fontSize: 11 }} />
                      <YAxis stroke="#8C939C" tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={TOOLTIP_STYLE} />
                      <Bar dataKey="ordersTotal" name="Orders" fill="#5B84B1" radius={[2, 2, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
