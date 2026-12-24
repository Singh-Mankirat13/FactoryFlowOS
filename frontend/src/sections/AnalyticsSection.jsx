import React from 'react'
import {
  Area,
  AreaChart,
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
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
    revenue: Number(p.revenue),
    expenditure: Number(p.expenditure),
    profit: Number(p.profit),
  }))

  const prodData = (analytics?.production_and_orders || []).map((p) => ({
    month: p.month,
    unitsProduced: Number(p.units_produced),
    ordersCompleted: Number(p.orders_completed),
    ordersTotal: Number(p.orders_total),
  }))

  const consumptionData = (analytics?.inventory_consumption || []).map((p) => ({
    category: p.category.split('&')[0].trim(),
    consumedValue: Number(p.consumed_value),
    unitsConsumed: Number(p.units_consumed),
  }))

  const supplierData = (analytics?.supplier_expenditure || []).map((s) => ({
    name: s.supplier_code.replace('SUP-', ''),
    spend: Number(s.recorded_spend),
    onTime: Number(s.on_time_rate),
  }))

  const employeeData = (analytics?.employee_performance || []).map((e) => ({
    name: e.name.split(' ')[0],
    outputScore: Number(e.output_score),
  }))

  return (
    <section id="analytics" className="border-t border-[#3A434D]/60 bg-[#15181A]/40">
      <div className="mx-auto max-w-[1440px] scroll-mt-16 px-4 py-14 sm:px-6">
        <HudSectionHeader
          code="DEPT // 06"
          title="Business & Manufacturing Analytics"
          subtitle="Live PostgreSQL aggregations for revenue, expenses, profit & loss, production volume, material consumption, supplier spend, and employee performance."
          badgeText={user ? 'POSTGRESQL LIVE' : undefined}
        />

        {!user ? (
          <AuthPromptState department="BUSINESS ANALYTICS" onOpenAuth={onOpenAuth} />
        ) : error ? (
          <div className="hud-panel rounded-[3px] p-6 font-mono text-xs text-[#E5C17B]">
            {error}
          </div>
        ) : loading && !analytics ? (
          <div className="hud-panel rounded-[3px] p-6 font-mono text-xs text-[#8C939C]">
            Aggregating PostgreSQL manufacturing telemetry...
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-2">
            {/* 1. Revenue, Expenditure & Profit */}
            <div className="hud-panel rounded-[3px] p-5">
              <div className="mb-4 flex items-center justify-between">
                <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                  Revenue, Expenditure &amp; Profit (PostgreSQL History)
                </h3>
                <span className="font-mono text-[10px] text-[#8C939C]">USD</span>
              </div>
              {finData.length === 0 ? (
                <EmptyChartBox message="No settled financial transactions recorded in PostgreSQL yet." />
              ) : (
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <AreaChart data={finData}>
                      <CartesianGrid stroke="#3A434D" strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="month" stroke="#8C939C" tick={{ fontSize: 11 }} />
                      <YAxis stroke="#8C939C" tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={TOOLTIP_STYLE} />
                      <Legend wrapperStyle={{ fontSize: '11px' }} />
                      <Area type="monotone" dataKey="revenue" name="Revenue" stroke="#BFD5E8" fill="#5B84B1" fillOpacity={0.25} />
                      <Area type="monotone" dataKey="expenditure" name="Expenditure" stroke="#C69C53" fill="#C69C53" fillOpacity={0.18} />
                      <Area type="monotone" dataKey="profit" name="Profit" stroke="#4F9A76" fill="#4F9A76" fillOpacity={0.25} />
                    </AreaChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            {/* 2. Production Volume & Order Completion */}
            <div className="hud-panel rounded-[3px] p-5">
              <div className="mb-4 flex items-center justify-between">
                <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                  Production Volume &amp; Order Completion
                </h3>
                <span className="font-mono text-[10px] text-[#8C939C]">ORDERS</span>
              </div>
              {prodData.length === 0 ? (
                <EmptyChartBox message="No production orders recorded in PostgreSQL yet." />
              ) : (
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <LineChart data={prodData}>
                      <CartesianGrid stroke="#3A434D" strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="month" stroke="#8C939C" tick={{ fontSize: 11 }} />
                      <YAxis stroke="#8C939C" tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={TOOLTIP_STYLE} />
                      <Legend wrapperStyle={{ fontSize: '11px' }} />
                      <Line type="monotone" dataKey="unitsProduced" name="Units Ordered" stroke="#BFD5E8" strokeWidth={2} dot={{ r: 3, fill: '#BFD5E8' }} />
                      <Line type="monotone" dataKey="ordersCompleted" name="Completed" stroke="#4F9A76" strokeWidth={2} dot={{ r: 3, fill: '#4F9A76' }} />
                      <Line type="monotone" dataKey="ordersTotal" name="Total Orders" stroke="#C69C53" strokeWidth={2} dot={{ r: 3, fill: '#C69C53' }} />
                    </LineChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            {/* 3. Inventory Consumption */}
            <div className="hud-panel rounded-[3px] p-5">
              <div className="mb-4 flex items-center justify-between">
                <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                  Material Consumption Cost by Category
                </h3>
                <span className="font-mono text-[10px] text-[#8C939C]">BOM USAGE</span>
              </div>
              {consumptionData.length === 0 ? (
                <EmptyChartBox message="No BOM material consumption records exist yet." />
              ) : (
                <div className="h-64 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={consumptionData}>
                      <CartesianGrid stroke="#3A434D" strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="category" stroke="#8C939C" tick={{ fontSize: 11 }} />
                      <YAxis stroke="#8C939C" tick={{ fontSize: 11 }} />
                      <Tooltip contentStyle={TOOLTIP_STYLE} />
                      <Bar dataKey="consumedValue" name="Consumed Cost ($)" fill="#5B84B1" radius={[2, 2, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            {/* 4. Supplier Spend & Employee Performance */}
            <div className="hud-panel rounded-[3px] p-5">
              <div className="mb-4 flex items-center justify-between">
                <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                  Supplier Expenditure &amp; Workforce Output Score
                </h3>
                <span className="font-mono text-[10px] text-[#8C939C]">SPEND // INDEX</span>
              </div>
              <div className="grid gap-4 sm:grid-cols-2">
                {supplierData.length === 0 ? (
                  <EmptyChartBox message="No supplier ledger records." />
                ) : (
                  <div className="h-60 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={supplierData}>
                        <CartesianGrid stroke="#3A434D" strokeDasharray="3 3" vertical={false} />
                        <XAxis dataKey="name" stroke="#8C939C" tick={{ fontSize: 10 }} />
                        <YAxis stroke="#8C939C" tick={{ fontSize: 10 }} />
                        <Tooltip contentStyle={TOOLTIP_STYLE} />
                        <Bar dataKey="spend" name="Recorded Spend ($)" fill="#C69C53" radius={[2, 2, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}

                {employeeData.length === 0 ? (
                  <EmptyChartBox message="No employee evaluations yet." />
                ) : (
                  <div className="h-60 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={employeeData}>
                        <CartesianGrid stroke="#3A434D" strokeDasharray="3 3" vertical={false} />
                        <XAxis dataKey="name" stroke="#8C939C" tick={{ fontSize: 10 }} />
                        <YAxis stroke="#8C939C" tick={{ fontSize: 10 }} />
                        <Tooltip contentStyle={TOOLTIP_STYLE} />
                        <Bar dataKey="outputScore" name="Output Score" fill="#4F9A76" radius={[2, 2, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                )}
              </div>
            </div>
          </div>
        )}
      </div>
    </section>
  )
}
