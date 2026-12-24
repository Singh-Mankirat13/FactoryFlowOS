import React, { useEffect, useMemo, useState } from 'react'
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
import { HudModal } from '../components/HudModal'
import { StatusBadge } from '../components/StatusBadge'
import { AuthPromptState } from '../components/AuthPromptState'
import { PlusIcon } from '../components/HudIcons'
import { employeesApi } from '../services/api'

function attendanceVariant(status) {
  if (status === 'Present') return 'healthy'
  if (status === 'Late') return 'low'
  return 'critical'
}

export function EmployeesSection({
  user,
  employees,
  departments,
  loading,
  error,
  onRefresh,
  onNotify,
  onOpenAuth,
}) {
  const [deptFilter, setDeptFilter] = useState('All')
  const [selectedId, setSelectedId] = useState('')
  const [createOpen, setCreateOpen] = useState(false)
  const [perfOpen, setPerfOpen] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState('')

  const [empDraft, setEmpDraft] = useState({
    employee_code: '',
    department_id: '',
    full_name: '',
    role_title: '',
    hourly_rate: '35.00',
    hire_date: '2026-01-15',
  })

  const [perfDraft, setPerfDraft] = useState({
    period_month: '2026-12',
    tasks_assigned: 40,
    tasks_completed: 38,
    defect_free_yield: '98.5',
    on_time_rate: '96.0',
    hours_logged: '160.0',
  })

  const canManage = user && ['Owner', 'Administrator', 'Manager'].includes(user.role)

  useEffect(() => {
    if (employees.length > 0 && (!selectedId || !employees.some((e) => e.id === selectedId))) {
      setSelectedId(employees[0].id)
    }
  }, [employees])

  const filtered = useMemo(() => {
    if (deptFilter === 'All') return employees
    return employees.filter((e) => e.department_id === deptFilter)
  }, [employees, deptFilter])

  const selectedEmployee =
    employees.find((e) => e.id === selectedId) || filtered[0] || null

  const handleMarkAttendance = async (emp, status) => {
    try {
      const today = new Date().toISOString().slice(0, 10)
      await employeesApi.recordAttendance(emp.id, {
        work_date: today,
        status,
        hours_worked: status === 'Leave' || status === 'Absent' ? 0 : 8,
      })
      onNotify('success', `Attendance for ${emp.full_name} set to ${status}.`)
      await onRefresh()
    } catch (err) {
      onNotify('error', err.message || 'Attendance update rejected.')
    }
  }

  const handleCreateEmployee = async (e) => {
    e.preventDefault()
    setFormError('')
    setSubmitting(true)
    try {
      await employeesApi.createEmployee({
        ...empDraft,
        hourly_rate: Number(empDraft.hourly_rate),
      })
      onNotify('success', `Onboarded ${empDraft.full_name} (${empDraft.employee_code}).`)
      setCreateOpen(false)
      await onRefresh()
    } catch (err) {
      setFormError(err.message || 'Failed to create employee.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleRecordPerformance = async (e) => {
    e.preventDefault()
    if (!selectedEmployee) return
    setFormError('')
    setSubmitting(true)
    try {
      await employeesApi.recordPerformance(selectedEmployee.id, {
        period_month: perfDraft.period_month,
        tasks_assigned: Number(perfDraft.tasks_assigned),
        tasks_completed: Number(perfDraft.tasks_completed),
        defect_free_yield: Number(perfDraft.defect_free_yield),
        on_time_rate: Number(perfDraft.on_time_rate),
        hours_logged: Number(perfDraft.hours_logged),
      })
      onNotify('success', `Recorded balanced evaluation for ${selectedEmployee.full_name}.`)
      setPerfOpen(false)
      await onRefresh()
    } catch (err) {
      setFormError(err.message || 'Failed to record evaluation.')
    } finally {
      setSubmitting(false)
    }
  }

  const chartData = (selectedEmployee?.performance_history || []).map((p) => ({
    month: p.period_month.slice(5),
    outputScore: Number(p.output_score),
    hours: Number(p.hours_logged),
  }))

  return (
    <section id="employees" className="mx-auto max-w-[1440px] scroll-mt-16 px-4 py-14 sm:px-6">
      <HudSectionHeader
        code="DEPT // 05"
        title="Workforce, Attendance & Balanced Performance"
        subtitle="Track department allocation, shift attendance, and multi-factor output score (completion, quality yield, and on-time rate — never hours alone)."
        badgeText={user ? 'POSTGRESQL LIVE' : undefined}
        action={
          canManage && departments.length > 0 ? (
            <button
              type="button"
              onClick={() => {
                setFormError('')
                setEmpDraft({
                  employee_code: '',
                  department_id: departments[0].id,
                  full_name: '',
                  role_title: '',
                  hourly_rate: '35.00',
                  hire_date: '2026-01-15',
                })
                setCreateOpen(true)
              }}
              className="inline-flex items-center gap-2 rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D]"
            >
              <PlusIcon className="h-3.5 w-3.5" />
              Onboard Staff
            </button>
          ) : null
        }
      />

      {!user ? (
        <AuthPromptState department="WORKFORCE" onOpenAuth={onOpenAuth} />
      ) : error ? (
        <div className="rounded-[3px] border border-[#B85C5C]/60 bg-[#B85C5C]/10 p-5 font-mono text-xs text-[#E59898]">
          Error loading workforce records: {error}
        </div>
      ) : (
        <>
          <div className="mb-5 flex flex-wrap gap-2">
            <button
              type="button"
              onClick={() => setDeptFilter('All')}
              className={`rounded-[2px] border px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider ${
                deptFilter === 'All'
                  ? 'border-[#BFD5E8] bg-[#2C3239] text-[#BFD5E8]'
                  : 'border-[#3A434D] bg-[#15181A] text-[#8C939C] hover:text-[#E8F0F5]'
              }`}
            >
              All Departments
            </button>
            {departments.map((dept) => (
              <button
                key={dept.id}
                type="button"
                onClick={() => setDeptFilter(dept.id)}
                className={`rounded-[2px] border px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider ${
                  deptFilter === dept.id
                    ? 'border-[#BFD5E8] bg-[#2C3239] text-[#BFD5E8]'
                    : 'border-[#3A434D] bg-[#15181A] text-[#8C939C] hover:text-[#E8F0F5]'
                }`}
              >
                {dept.name} ({dept.employee_count})
              </button>
            ))}
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            <div className="hud-panel overflow-x-auto rounded-[3px] lg:col-span-7">
              <table className="w-full min-w-[660px] border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-[#3A434D] bg-[#15181A] font-mono text-[10px] uppercase tracking-wider text-[#8C939C]">
                    <th className="px-4 py-3">Staff</th>
                    <th className="px-4 py-3">Department</th>
                    <th className="px-4 py-3">Attendance</th>
                    <th className="px-4 py-3">Hours</th>
                    <th className="px-4 py-3">Tasks</th>
                    <th className="px-4 py-3">Yield</th>
                    <th className="px-4 py-3">Output Score</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#3A434D]/60">
                  {loading ? (
                    <tr>
                      <td colSpan={7} className="px-4 py-8 text-center font-mono text-[#8C939C]">
                        Loading employee telemetry...
                      </td>
                    </tr>
                  ) : filtered.length === 0 ? (
                    <tr>
                      <td colSpan={7} className="px-4 py-8 text-center font-mono text-[#8C939C]">
                        No employees in this department.
                      </td>
                    </tr>
                  ) : (
                    filtered.map((emp) => {
                      const isSelected = selectedEmployee?.id === emp.id
                      const lp = emp.latest_performance
                      return (
                        <tr
                          key={emp.id}
                          onClick={() => setSelectedId(emp.id)}
                          className={`cursor-pointer transition ${
                            isSelected ? 'bg-[#2C3239]/70' : 'hover:bg-[#1D2126]/70'
                          }`}
                        >
                          <td className="px-4 py-3">
                            <span className="font-mono text-[11px] text-[#BFD5E8]">
                              {emp.employee_code}
                            </span>
                            <p className="font-medium text-[#E8F0F5]">{emp.full_name}</p>
                            <p className="text-[11px] text-[#8C939C]">{emp.role_title}</p>
                          </td>
                          <td className="px-4 py-3 text-[#8C939C]">{emp.department_name}</td>
                          <td className="px-4 py-3">
                            <StatusBadge
                              label={emp.latest_attendance || 'Unmarked'}
                              variant={attendanceVariant(emp.latest_attendance || 'Absent')}
                            />
                          </td>
                          <td className="px-4 py-3 font-mono text-[#8C939C]">
                            {Number(emp.total_hours_logged).toFixed(0)}h
                          </td>
                          <td className="px-4 py-3 font-mono text-[#E8F0F5]">
                            {lp ? `${lp.tasks_completed}/${lp.tasks_assigned}` : '—'}
                          </td>
                          <td className="px-4 py-3 font-mono text-[#8FD4B0]">
                            {lp ? `${lp.defect_free_yield}%` : '—'}
                          </td>
                          <td className="px-4 py-3 font-mono font-semibold text-[#BFD5E8]">
                            {lp ? `${lp.output_score}/100` : '—'}
                          </td>
                        </tr>
                      )
                    })
                  )}
                </tbody>
              </table>
            </div>

            <div className="hud-panel rounded-[3px] p-5 lg:col-span-5">
              {selectedEmployee ? (
                <div className="space-y-4">
                  <div className="flex flex-wrap items-start justify-between gap-2 border-b border-[#3A434D] pb-3">
                    <div>
                      <p className="font-mono text-[11px] text-[#BFD5E8]">
                        {selectedEmployee.employee_code} // {selectedEmployee.department_name}
                      </p>
                      <h3 className="mt-1 text-lg font-semibold text-[#E8F0F5]">
                        {selectedEmployee.full_name}
                      </h3>
                      <p className="text-xs text-[#8C939C]">{selectedEmployee.role_title}</p>
                    </div>
                    <div className="flex flex-wrap gap-1.5">
                      {['Present', 'Late', 'Leave'].map((st) => (
                        <button
                          key={st}
                          type="button"
                          onClick={() => handleMarkAttendance(selectedEmployee, st)}
                          className={`rounded-[2px] border px-2 py-1 font-mono text-[10px] uppercase ${
                            selectedEmployee.latest_attendance === st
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
                        {selectedEmployee.latest_performance
                          ? `${selectedEmployee.latest_performance.task_completion_rate}%`
                          : '—'}
                      </span>
                    </div>
                    <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3">
                      <span className="block text-[10px] text-[#8C939C]">YIELD RATE</span>
                      <span className="mt-1 block text-base text-[#8FD4B0]">
                        {selectedEmployee.latest_performance
                          ? `${selectedEmployee.latest_performance.defect_free_yield}%`
                          : '—'}
                      </span>
                    </div>
                    <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3">
                      <span className="block text-[10px] text-[#8C939C]">ON-TIME</span>
                      <span className="mt-1 block text-base text-[#BFD5E8]">
                        {selectedEmployee.latest_performance
                          ? `${selectedEmployee.latest_performance.on_time_rate}%`
                          : '—'}
                      </span>
                    </div>
                  </div>

                  <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3">
                    <div className="mb-2 flex items-center justify-between font-mono text-[10px] uppercase text-[#8C939C]">
                      <span>Output Score vs Hours Logged</span>
                      {canManage && (
                        <button
                          type="button"
                          onClick={() => {
                            setFormError('')
                            setPerfOpen(true)
                          }}
                          className="text-[#BFD5E8] hover:underline"
                        >
                          + Log Evaluation
                        </button>
                      )}
                    </div>
                    {chartData.length > 0 ? (
                      <div className="h-44 w-full">
                        <ResponsiveContainer width="100%" height="100%">
                          <BarChart data={chartData}>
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
                            <Bar dataKey="outputScore" name="Output Score" fill="#5B84B1" radius={[2, 2, 0, 0]} />
                            <Bar dataKey="hours" name="Hours Logged" fill="#C69C53" radius={[2, 2, 0, 0]} />
                          </BarChart>
                        </ResponsiveContainer>
                      </div>
                    ) : (
                      <p className="py-6 text-center font-mono text-xs text-[#8C939C]">
                        No monthly evaluations recorded yet.
                      </p>
                    )}
                  </div>
                </div>
              ) : (
                <p className="font-mono text-xs text-[#8C939C]">
                  Select an employee to view attendance and output telemetry.
                </p>
              )}
            </div>
          </div>
        </>
      )}

      <HudModal
        isOpen={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Onboard Workshop Employee"
        subtitle="Creates employee record in PostgreSQL"
      >
        <form onSubmit={handleCreateEmployee} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              type="text"
              required
              placeholder="Employee Code (e.g. FF-140)"
              value={empDraft.employee_code}
              onChange={(e) => setEmpDraft({ ...empDraft, employee_code: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
            <select
              value={empDraft.department_id}
              onChange={(e) => setEmpDraft({ ...empDraft, department_id: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            >
              {departments.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.name}
                </option>
              ))}
            </select>
          </div>
          <input
            type="text"
            required
            placeholder="Full Name"
            value={empDraft.full_name}
            onChange={(e) => setEmpDraft({ ...empDraft, full_name: e.target.value })}
            className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
          />
          <input
            type="text"
            required
            placeholder="Role Title (e.g. CNC Machinist)"
            value={empDraft.role_title}
            onChange={(e) => setEmpDraft({ ...empDraft, role_title: e.target.value })}
            className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              type="number"
              step="0.01"
              value={empDraft.hourly_rate}
              onChange={(e) => setEmpDraft({ ...empDraft, hourly_rate: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
            <input
              type="date"
              value={empDraft.hire_date}
              onChange={(e) => setEmpDraft({ ...empDraft, hire_date: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
          </div>
          {formError && <p className="font-mono text-xs text-[#E59898]">{formError}</p>}
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setCreateOpen(false)}
              className="rounded-[2px] border border-[#3A434D] bg-[#15181A] px-4 py-2 font-mono text-xs text-[#8C939C]"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs text-[#E8F0F5]"
            >
              {submitting ? 'Saving...' : 'Create Profile'}
            </button>
          </div>
        </form>
      </HudModal>

      <HudModal
        isOpen={perfOpen}
        onClose={() => setPerfOpen(false)}
        title={`Monthly Evaluation // ${selectedEmployee?.full_name || ''}`}
        subtitle="Backend computes balanced Output Score (40% Completion, 35% Yield, 25% On-Time)"
      >
        <form onSubmit={handleRecordPerformance} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block font-mono text-[10px] text-[#8C939C]">MONTH</label>
              <input
                type="text"
                value={perfDraft.period_month}
                onChange={(e) => setPerfDraft({ ...perfDraft, period_month: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] text-[#8C939C]">ASSIGNED</label>
              <input
                type="number"
                min="0"
                value={perfDraft.tasks_assigned}
                onChange={(e) => setPerfDraft({ ...perfDraft, tasks_assigned: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] text-[#8C939C]">COMPLETED</label>
              <input
                type="number"
                min="0"
                value={perfDraft.tasks_completed}
                onChange={(e) => setPerfDraft({ ...perfDraft, tasks_completed: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block font-mono text-[10px] text-[#8C939C]">YIELD %</label>
              <input
                type="number"
                step="0.1"
                value={perfDraft.defect_free_yield}
                onChange={(e) => setPerfDraft({ ...perfDraft, defect_free_yield: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] text-[#8C939C]">ON-TIME %</label>
              <input
                type="number"
                step="0.1"
                value={perfDraft.on_time_rate}
                onChange={(e) => setPerfDraft({ ...perfDraft, on_time_rate: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] text-[#8C939C]">HOURS</label>
              <input
                type="number"
                step="0.5"
                value={perfDraft.hours_logged}
                onChange={(e) => setPerfDraft({ ...perfDraft, hours_logged: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
          </div>
          {formError && <p className="font-mono text-xs text-[#E59898]">{formError}</p>}
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setPerfOpen(false)}
              className="rounded-[2px] border border-[#3A434D] bg-[#15181A] px-4 py-2 font-mono text-xs text-[#8C939C]"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs text-[#E8F0F5]"
            >
              {submitting ? 'Saving...' : 'Save Evaluation'}
            </button>
          </div>
        </form>
      </HudModal>
    </section>
  )
}
