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
import { ANALYTICS_TREND_DEV, CONSUMPTION_BY_CATEGORY_DEV } from '../data/demoData'

const TOOLTIP_STYLE = {
  backgroundColor: '#15181A',
  border: '1px solid #3A434D',
  color: '#E8F0F5',
  fontSize: '12px',
}

export function AnalyticsSection({ suppliers, employees, isDevData = true }) {
  const supplierSpendData = suppliers.map((s, idx) => ({
    name: s.code.replace('SUP-', ''),
    spend: [44200, 38600, 22900, 12850][idx] || 15000,
    sla: s.onTimeRate,
  }))

  const employeePerfData = employees.map((e) => ({
    name: e.name.split(' ')[0],
    outputIndex: Math.round(
      ((e.tasksCompleted / e.tasksAssigned) * 100) * 0.4 +
        e.defectFreeYield * 0.35 +
        e.onTimeRate * 0.25,
    ),
    hours: e.hoursThisMonth,
  }))

  return (
    <section id="analytics" className="border-t border-[#3A434D]/60 bg-[#15181A]/40">
      <div className="mx-auto max-w-[1440px] scroll-mt-16 px-4 py-14 sm:px-6">
        <HudSectionHeader
          code="DEPT // 06"
          title="Business & Manufacturing Analytics"
          subtitle="Revenue vs expenditure P&L, production output, material consumption by category, supplier spend, and balanced employee output telemetry."
          isDevData={isDevData}
        />

        <div className="grid gap-6 lg:grid-cols-2">
          {/* Chart 1: Revenue, Expenditure & Profit */}
          <div className="hud-panel rounded-[3px] p-5">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                Revenue, Expenditure &amp; Operating Profit (6M)
              </h3>
              <span className="font-mono text-[10px] text-[#8C939C]">USD</span>
            </div>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <AreaChart data={ANALYTICS_TREND_DEV}>
                  <CartesianGrid stroke="#3A434D" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="month" stroke="#8C939C" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#8C939C" tick={{ fontSize: 11 }} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Area
                    type="monotone"
                    dataKey="revenue"
                    name="Revenue"
                    stroke="#BFD5E8"
                    fill="#5B84B1"
                    fillOpacity={0.25}
                  />
                  <Area
                    type="monotone"
                    dataKey="expenditure"
                    name="Expenditure"
                    stroke="#C69C53"
                    fill="#C69C53"
                    fillOpacity={0.18}
                  />
                  <Area
                    type="monotone"
                    dataKey="profit"
                    name="Net Profit"
                    stroke="#4F9A76"
                    fill="#4F9A76"
                    fillOpacity={0.25}
                  />
                </AreaChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Chart 2: Production Volume & Historical Order Trends */}
          <div className="hud-panel rounded-[3px] p-5">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                Production Units &amp; Completed Orders
              </h3>
              <span className="font-mono text-[10px] text-[#8C939C]">MONTHLY FLOW</span>
            </div>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={ANALYTICS_TREND_DEV}>
                  <CartesianGrid stroke="#3A434D" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="month" stroke="#8C939C" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#8C939C" tick={{ fontSize: 11 }} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                  <Legend wrapperStyle={{ fontSize: '11px' }} />
                  <Line
                    type="monotone"
                    dataKey="unitsProduced"
                    name="Assemblies Produced"
                    stroke="#BFD5E8"
                    strokeWidth={2}
                    dot={{ r: 3, fill: '#BFD5E8' }}
                  />
                  <Line
                    type="monotone"
                    dataKey="ordersCompleted"
                    name="Orders Completed"
                    stroke="#4F9A76"
                    strokeWidth={2}
                    dot={{ r: 3, fill: '#4F9A76' }}
                  />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Chart 3: Inventory Consumption & Supplier Spending */}
          <div className="hud-panel rounded-[3px] p-5">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                Material Consumption Value by Department Category
              </h3>
              <span className="font-mono text-[10px] text-[#8C939C]">CONSUMPTION</span>
            </div>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={CONSUMPTION_BY_CATEGORY_DEV}>
                  <CartesianGrid stroke="#3A434D" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="category" stroke="#8C939C" tick={{ fontSize: 11 }} />
                  <YAxis stroke="#8C939C" tick={{ fontSize: 11 }} />
                  <Tooltip contentStyle={TOOLTIP_STYLE} />
                  <Bar
                    dataKey="consumedValue"
                    name="Consumed Cost ($)"
                    fill="#5B84B1"
                    radius={[2, 2, 0, 0]}
                  />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          {/* Chart 4: Supplier Expenditure & Employee Performance */}
          <div className="hud-panel rounded-[3px] p-5">
            <div className="mb-4 flex items-center justify-between">
              <h3 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                Supplier Spend &amp; Workforce Output Comparison
              </h3>
              <span className="font-mono text-[10px] text-[#8C939C]">SLA // INDEX</span>
            </div>
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={supplierSpendData}>
                    <CartesianGrid stroke="#3A434D" strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="name" stroke="#8C939C" tick={{ fontSize: 10 }} />
                    <YAxis stroke="#8C939C" tick={{ fontSize: 10 }} />
                    <Tooltip contentStyle={TOOLTIP_STYLE} />
                    <Bar
                      dataKey="spend"
                      name="Vendor Spend ($)"
                      fill="#C69C53"
                      radius={[2, 2, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
              <div className="h-60 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={employeePerfData}>
                    <CartesianGrid stroke="#3A434D" strokeDasharray="3 3" vertical={false} />
                    <XAxis dataKey="name" stroke="#8C939C" tick={{ fontSize: 10 }} />
                    <YAxis stroke="#8C939C" tick={{ fontSize: 10 }} />
                    <Tooltip contentStyle={TOOLTIP_STYLE} />
                    <Bar
                      dataKey="outputIndex"
                      name="Output Index"
                      fill="#4F9A76"
                      radius={[2, 2, 0, 0]}
                    />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          </div>
        </div>
      </div>
    </section>
  )
}
