import React, { useMemo, useState } from 'react'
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
import { StatusBadge } from '../components/StatusBadge'

function computeBalancedScore(emp) {
  const completionRate = emp.tasksAssigned ? (emp.tasksCompleted / emp.tasksAssigned) * 100 : 0
  return Math.round(completionRate * 0.4 + emp.defectFreeYield * 0.35 + emp.onTimeRate * 0.25)
}

function attendanceVariant(status) {
  if (status === 'Present') return 'healthy'
  if (status === 'Late') return 'low'
  return 'critical'
}

export function EmployeesSection({ employees, onMarkAttendance, isDevData = true }) {
  const [deptFilter, setDeptFilter] = useState('All')
  const [selectedId, setSelectedId] = useState(employees[0]?.id || '')

  const departments = useMemo(
    () => ['All', ...new Set(employees.map((e) => e.department))],
    [employees],
  )

  const filtered = useMemo(() => {
    if (deptFilter === 'All') return employees
    return employees.filter((e) => e.department === deptFilter)
  }, [employees, deptFilter])

  const selectedEmployee =
    employees.find((e) => e.id === selectedId) || filtered[0] || null

  return (
    <section id="employees" className="mx-auto max-w-[1440px] scroll-mt-16 px-4 py-14 sm:px-6">
      <HudSectionHeader
        code="DEPT // 05"
        title="Workforce, Attendance & Balanced Performance"
        subtitle="Track departmental allocation, shift attendance, and multi-factor productivity (task completion, quality yield, and timeliness — never raw hours alone)."
        isDevData={isDevData}
      />

      <div className="mb-5 flex flex-wrap gap-2">
        {departments.map((dept) => (
          <button
            key={dept}
            type="button"
            onClick={() => setDeptFilter(dept)}
            className={`rounded-[2px] border px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider ${
              deptFilter === dept
                ? 'border-[#BFD5E8] bg-[#2C3239] text-[#BFD5E8]'
                : 'border-[#3A434D] bg-[#15181A] text-[#8C939C] hover:text-[#E8F0F5]'
            }`}
          >
            {dept}
          </button>
        ))}
      </div>

      <div className="grid gap-6 lg:grid-cols-12">
        {/* Employee Directory Table */}
        <div className="hud-panel overflow-x-auto rounded-[3px] lg:col-span-7">
          <table className="w-full min-w-[660px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#3A434D] bg-[#15181A] font-mono text-[10px] uppercase tracking-wider text-[#8C939C]">
                <th className="px-4 py-3">Staff</th>
                <th className="px-4 py-3">Department</th>
                <th className="px-4 py-3">Attendance</th>
                <th className="px-4 py-3">Hours</th>
                <th className="px-4 py-3">Tasks Done</th>
                <th className="px-4 py-3">Quality Yield</th>
                <th className="px-4 py-3">Output Index</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#3A434D]/60">
              {filtered.map((emp) => {
                const balanced = computeBalancedScore(emp)
                const isSelected = selectedEmployee?.id === emp.id
                return (
                  <tr
                    key={emp.id}
                    onClick={() => setSelectedId(emp.id)}
                    className={`cursor-pointer transition ${
                      isSelected ? 'bg-[#2C3239]/70' : 'hover:bg-[#1D2126]/70'
                    }`}
                  >
                    <td className="px-4 py-3">
                      <span className="font-mono text-[11px] text-[#BFD5E8]">{emp.code}</span>
                      <p className="font-medium text-[#E8F0F5]">{emp.name}</p>
                      <p className="text-[11px] text-[#8C939C]">{emp.roleTitle}</p>
                    </td>
                    <td className="px-4 py-3 text-[#8C939C]">{emp.department}</td>
                    <td className="px-4 py-3">
                      <StatusBadge
                        label={emp.attendance}
                        variant={attendanceVariant(emp.attendance)}
                      />
                    </td>
                    <td className="px-4 py-3 font-mono text-[#8C939C]">{emp.hoursThisMonth}h</td>
                    <td className="px-4 py-3 font-mono text-[#E8F0F5]">
                      {emp.tasksCompleted}/{emp.tasksAssigned}
                    </td>
                    <td className="px-4 py-3 font-mono text-[#8FD4B0]">
                      {emp.defectFreeYield}%
                    </td>
                    <td className="px-4 py-3 font-mono font-semibold text-[#BFD5E8]">
                      {balanced}/100
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>

        {/* Profile & Monthly Performance History */}
        <div className="hud-panel rounded-[3px] p-5 lg:col-span-5">
          {selectedEmployee ? (
            <div className="space-y-4">
              <div className="flex flex-wrap items-start justify-between gap-2 border-b border-[#3A434D] pb-3">
                <div>
                  <p className="font-mono text-[11px] text-[#BFD5E8]">
                    {selectedEmployee.code} // {selectedEmployee.department}
                  </p>
                  <h3 className="mt-1 text-lg font-semibold text-[#E8F0F5]">
                    {selectedEmployee.name}
                  </h3>
                  <p className="text-xs text-[#8C939C]">{selectedEmployee.roleTitle}</p>
                </div>
                <div className="flex gap-1.5">
                  {['Present', 'Late', 'Leave'].map((st) => (
                    <button
                      key={st}
                      type="button"
                      onClick={() => onMarkAttendance(selectedEmployee.id, st)}
                      className={`rounded-[2px] border px-2 py-1 font-mono text-[10px] uppercase ${
                        selectedEmployee.attendance === st
                          ? 'border-[#BFD5E8] bg-[#2C3239] text-[#BFD5E8]'
                          : 'border-[#3A434D] bg-[#15181A] text-[#8C939C]'
                      }`}
                    >
                      {st}
                    </button>
                  ))}
                </div>
              </div>

              <div className="grid grid-cols-3 gap-2.5 font-mono">
                <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3">
                  <span className="block text-[10px] text-[#8C939C]">TASK RATE</span>
                  <span className="mt-1 block text-base text-[#E8F0F5]">
                    {Math.round(
                      (selectedEmployee.tasksCompleted / selectedEmployee.tasksAssigned) * 100,
                    )}
                    %
                  </span>
                </div>
                <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3">
                  <span className="block text-[10px] text-[#8C939C]">YIELD RATE</span>
                  <span className="mt-1 block text-base text-[#8FD4B0]">
                    {selectedEmployee.defectFreeYield}%
                  </span>
                </div>
                <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3">
                  <span className="block text-[10px] text-[#8C939C]">ON-TIME</span>
                  <span className="mt-1 block text-base text-[#BFD5E8]">
                    {selectedEmployee.onTimeRate}%
                  </span>
                </div>
              </div>

              <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3">
                <div className="mb-2 flex items-center justify-between font-mono text-[10px] uppercase text-[#8C939C]">
                  <span>Monthly Output Index vs Hours Logged</span>
                  <span className="text-[#BFD5E8]">4-Month History</span>
                </div>
                <div className="h-44 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={selectedEmployee.monthlyHistory}>
                      <CartesianGrid stroke="#3A434D" strokeDasharray="3 3" vertical={false} />
                      <XAxis dataKey="month" stroke="#8C939C" tick={{ fontSize: 11 }} />
                      <YAxis stroke="#8C939C" tick={{ fontSize: 11 }} />
                      <Tooltip
                        contentStyle={{
                          backgroundColor: '#15181A',
                          borderColor: '#3A434D',
                          color: '#E8F0F5',
                          fontSize: '12px',
                        }}
                      />
                      <Bar dataKey="outputScore" name="Output Index" fill="#5B84B1" radius={[2, 2, 0, 0]} />
                      <Bar dataKey="hours" name="Hours Logged" fill="#C69C53" radius={[2, 2, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
                <p className="mt-2 font-mono text-[10px] text-[#8C939C]">
                  Note: High hours with lower completion/yield lowers the Output Index — preventing overtime bias.
                </p>
              </div>
            </div>
          ) : (
            <p className="font-mono text-xs text-[#8C939C]">Select an employee to view telemetry.</p>
          )}
        </div>
      </div>
    </section>
  )
}
