import React, { useEffect, useMemo, useState } from 'react'
import { HudSectionHeader } from '../components/HudSectionHeader'
import { HudModal } from '../components/HudModal'
import { StatusBadge } from '../components/StatusBadge'
import { AuthPromptState } from '../components/AuthPromptState'
import { PlusIcon } from '../components/HudIcons'
import { ordersApi } from '../services/api'

function orderStatusVariant(status) {
  if (status === 'Completed') return 'healthy'
  if (status === 'In Production') return 'info'
  if (status === 'Pending') return 'low'
  return 'critical'
}

export function OrdersSection({
  user,
  orders,
  inventory,
  financials,
  loading,
  error,
  onRefresh,
  onNotify,
  onOpenAuth,
}) {
  const [statusFilter, setStatusFilter] = useState('All')
  const [selectedOrderId, setSelectedOrderId] = useState('')
  const [createOpen, setCreateOpen] = useState(false)
  const [consumeOrder, setConsumeOrder] = useState(null)
  const [bomRows, setBomRows] = useState([])
  const [submitting, setSubmitting] = useState(false)
  const [modalError, setModalError] = useState('')

  const [draft, setDraft] = useState({
    customer_name: '',
    product_name: '',
    quantity: 2,
    unit_price: '7500.00',
    labor_overhead: '1200.00',
  })

  const canManage = user && ['Owner', 'Administrator', 'Manager'].includes(user.role)

  useEffect(() => {
    if (orders.length > 0 && (!selectedOrderId || !orders.some((o) => o.id === selectedOrderId))) {
      setSelectedOrderId(orders[0].id)
    }
  }, [orders])

  const filteredOrders = useMemo(() => {
    if (statusFilter === 'All') return orders
    return orders.filter((o) => o.status === statusFilter)
  }, [orders, statusFilter])

  const selectedOrder =
    orders.find((o) => o.id === selectedOrderId) || filteredOrders[0] || null

  const handleCreateOrder = async (e) => {
    e.preventDefault()
    setModalError('')
    setSubmitting(true)
    try {
      const created = await ordersApi.create({
        customer_name: draft.customer_name,
        labor_overhead: Number(draft.labor_overhead),
        items: [
          {
            product_name: draft.product_name,
            quantity: Number(draft.quantity),
            unit_price: Number(draft.unit_price),
          },
        ],
      })
      onNotify('success', `Created Pending work order ${created.order_number}.`)
      setCreateOpen(false)
      setSelectedOrderId(created.id)
      setDraft({
        customer_name: '',
        product_name: '',
        quantity: 2,
        unit_price: '7500.00',
        labor_overhead: '1200.00',
      })
      await onRefresh()
    } catch (err) {
      setModalError(err.message || 'Unable to create order.')
    } finally {
      setSubmitting(false)
    }
  }

  const openConsumeModal = (order) => {
    setModalError('')
    setConsumeOrder(order)
    setBomRows(
      inventory.length > 0 ? [{ inventory_id: inventory[0].id, quantity_used: 1 }] : [],
    )
  }

  const handleConsumeSubmit = async (e) => {
    e.preventDefault()
    if (!consumeOrder || bomRows.length === 0) return
    setModalError('')
    setSubmitting(true)
    try {
      await ordersApi.consume(
        consumeOrder.id,
        bomRows.map((r) => ({ inventory_id: r.inventory_id, quantity_used: Number(r.quantity_used) })),
      )
      onNotify(
        'success',
        `Order ${consumeOrder.order_number} moved to In Production with atomic stock & ledger updates.`,
      )
      setConsumeOrder(null)
      await onRefresh()
    } catch (err) {
      setModalError(err.message || 'Consumption transaction failed.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleStatusChange = async (order, nextStatus) => {
    try {
      await ordersApi.updateStatus(order.id, nextStatus)
      onNotify('success', `Order ${order.order_number} marked ${nextStatus}.`)
      await onRefresh()
    } catch (err) {
      onNotify('error', err.message || 'Status update failed.')
    }
  }

  return (
    <section id="orders" className="mx-auto max-w-[1440px] scroll-mt-16 px-4 py-14 sm:px-6">
      <HudSectionHeader
        code="DEPT // 03"
        title="Orders, Material Consumption & Financial Ledger"
        subtitle="Create work orders, execute atomic PostgreSQL BOM deductions, and monitor backend-calculated P&L and liquidity."
        badgeText={user ? 'POSTGRESQL LIVE' : undefined}
        action={
          canManage ? (
            <button
              type="button"
              onClick={() => {
                setModalError('')
                setCreateOpen(true)
              }}
              className="inline-flex items-center gap-2 rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D]"
            >
              <PlusIcon className="h-3.5 w-3.5" />
              New Work Order
            </button>
          ) : null
        }
      />

      {!user ? (
        <AuthPromptState department="ORDERS & LEDGER" onOpenAuth={onOpenAuth} />
      ) : error ? (
        <div className="rounded-[3px] border border-[#B85C5C]/60 bg-[#B85C5C]/10 p-5 font-mono text-xs text-[#E59898]">
          Error loading orders: {error}
        </div>
      ) : (
        <>
          <div className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
            <div className="hud-panel rounded-[3px] p-3.5">
              <p className="font-mono text-[10px] uppercase text-[#8C939C]">Revenue</p>
              <p className="mt-1.5 font-mono text-lg text-[#BFD5E8]">
                ${Number(financials?.revenue || 0).toLocaleString()}
              </p>
            </div>
            <div className="hud-panel rounded-[3px] p-3.5">
              <p className="font-mono text-[10px] uppercase text-[#8C939C]">Expenses</p>
              <p className="mt-1.5 font-mono text-lg text-[#E5C17B]">
                ${Number(financials?.expenses || 0).toLocaleString()}
              </p>
            </div>
            <div className="hud-panel rounded-[3px] p-3.5">
              <p className="font-mono text-[10px] uppercase text-[#8C939C]">Net Profit</p>
              <p className="mt-1.5 font-mono text-lg text-[#8FD4B0]">
                ${Number(financials?.profit || 0).toLocaleString()}
              </p>
            </div>
            <div className="hud-panel rounded-[3px] p-3.5">
              <p className="font-mono text-[10px] uppercase text-[#8C939C]">Cash Balance</p>
              <p className="mt-1.5 font-mono text-lg text-[#E8F0F5]">
                ${Number(financials?.cash_balance || 0).toLocaleString()}
              </p>
            </div>
            <div className="hud-panel rounded-[3px] p-3.5">
              <p className="font-mono text-[10px] uppercase text-[#8C939C]">Receivables</p>
              <p className="mt-1.5 font-mono text-lg text-[#BFD5E8]">
                ${Number(financials?.receivables || 0).toLocaleString()}
              </p>
            </div>
            <div className="hud-panel rounded-[3px] p-3.5">
              <p className="font-mono text-[10px] uppercase text-[#8C939C]">Payables</p>
              <p className="mt-1.5 font-mono text-lg text-[#E59898]">
                ${Number(financials?.payables || 0).toLocaleString()}
              </p>
            </div>
          </div>

          <div className="mb-4 flex flex-wrap gap-2">
            {['All', 'Pending', 'In Production', 'Completed', 'Cancelled'].map((st) => (
              <button
                key={st}
                type="button"
                onClick={() => setStatusFilter(st)}
                className={`rounded-[2px] border px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider ${
                  statusFilter === st
                    ? 'border-[#BFD5E8] bg-[#2C3239] text-[#BFD5E8]'
                    : 'border-[#3A434D] bg-[#15181A] text-[#8C939C] hover:text-[#E8F0F5]'
                }`}
              >
                {st}
              </button>
            ))}
          </div>

          <div className="grid gap-6 lg:grid-cols-12">
            <div className="hud-panel overflow-x-auto rounded-[3px] lg:col-span-7">
              <table className="w-full min-w-[620px] border-collapse text-left text-xs">
                <thead>
                  <tr className="border-b border-[#3A434D] bg-[#15181A] font-mono text-[10px] uppercase tracking-wider text-[#8C939C]">
                    <th className="px-4 py-3">Order #</th>
                    <th className="px-4 py-3">Client / Assembly</th>
                    <th className="px-4 py-3">Revenue</th>
                    <th className="px-4 py-3">Prod. Cost</th>
                    <th className="px-4 py-3">Status</th>
                    <th className="px-4 py-3">Updated</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#3A434D]/60">
                  {loading ? (
                    <tr>
                      <td colSpan={6} className="px-4 py-8 text-center font-mono text-[#8C939C]">
                        Loading production orders...
                      </td>
                    </tr>
                  ) : filteredOrders.length === 0 ? (
                    <tr>
                      <td colSpan={6} className="px-4 py-8 text-center font-mono text-[#8C939C]">
                        No orders in "{statusFilter}" status.
                      </td>
                    </tr>
                  ) : (
                    filteredOrders.map((order) => {
                      const isSelected = selectedOrder?.id === order.id
                      return (
                        <tr
                          key={order.id}
                          onClick={() => setSelectedOrderId(order.id)}
                          className={`cursor-pointer transition ${
                            isSelected ? 'bg-[#2C3239]/70' : 'hover:bg-[#1D2126]/70'
                          }`}
                        >
                          <td className="px-4 py-3 font-mono text-[#BFD5E8]">
                            {order.order_number}
                          </td>
                          <td className="px-4 py-3">
                            <p className="font-medium text-[#E8F0F5]">{order.customer_name}</p>
                            <p className="text-[#8C939C]">
                              {order.items.map((i) => `${i.quantity}x ${i.product_name}`).join(', ')}
                            </p>
                          </td>
                          <td className="px-4 py-3 font-mono text-[#E8F0F5]">
                            ${Number(order.total_revenue).toLocaleString()}
                          </td>
                          <td className="px-4 py-3 font-mono text-[#E5C17B]">
                            ${Number(order.total_production_cost).toLocaleString()}
                          </td>
                          <td className="px-4 py-3">
                            <StatusBadge
                              label={order.status}
                              variant={orderStatusVariant(order.status)}
                            />
                          </td>
                          <td className="px-4 py-3 font-mono text-[11px] text-[#8C939C]">
                            {new Date(order.updated_at).toLocaleDateString()}
                          </td>
                        </tr>
                      )
                    })
                  )}
                </tbody>
              </table>
            </div>

            <div className="hud-panel rounded-[3px] p-5 lg:col-span-5">
              {selectedOrder ? (
                <div className="space-y-4">
                  <div className="flex items-start justify-between border-b border-[#3A434D] pb-3">
                    <div>
                      <span className="font-mono text-[11px] text-[#BFD5E8]">
                        {selectedOrder.order_number}
                      </span>
                      <h3 className="mt-1 text-base font-semibold text-[#E8F0F5]">
                        {selectedOrder.customer_name}
                      </h3>
                      <p className="font-mono text-[11px] text-[#8C939C]">
                        Created {new Date(selectedOrder.created_at).toLocaleString()}
                      </p>
                    </div>
                    <StatusBadge
                      label={selectedOrder.status}
                      variant={orderStatusVariant(selectedOrder.status)}
                    />
                  </div>

                  <div>
                    <h4 className="mb-2 font-mono text-[11px] uppercase tracking-wider text-[#BFD5E8]">
                      Ordered Line Items
                    </h4>
                    <div className="space-y-1.5">
                      {selectedOrder.items.map((item) => (
                        <div
                          key={item.id}
                          className="flex items-center justify-between rounded-[2px] border border-[#3A434D] bg-[#15181A] px-3 py-2 text-xs"
                        >
                          <span className="text-[#E8F0F5]">
                            {item.quantity}× {item.product_name}
                          </span>
                          <span className="font-mono text-[#BFD5E8]">
                            ${Number(item.line_total).toLocaleString()}
                          </span>
                        </div>
                      ))}
                    </div>
                  </div>

                  <div>
                    <h4 className="mb-2 font-mono text-[11px] uppercase tracking-wider text-[#BFD5E8]">
                      Material Consumption &amp; Production Cost
                    </h4>
                    {selectedOrder.consumptions.length > 0 ? (
                      <div className="space-y-1.5">
                        {selectedOrder.consumptions.map((mat) => (
                          <div
                            key={mat.id}
                            className="flex items-center justify-between rounded-[2px] border border-[#3A434D] bg-[#15181A] px-3 py-2 text-xs"
                          >
                            <div>
                              <span className="font-mono text-[#BFD5E8]">{mat.sku}</span>
                              <span className="ml-2 text-[#E8F0F5]">{mat.part_name}</span>
                            </div>
                            <span className="font-mono text-[#E5C17B]">
                              -{mat.quantity_used} (${Number(mat.total_cost).toLocaleString()})
                            </span>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3 font-mono text-xs text-[#8C939C]">
                        No materials deducted yet. Use BOM allocation below to start production.
                      </p>
                    )}

                    <div className="mt-3 grid grid-cols-3 gap-2 font-mono text-xs">
                      <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-2.5">
                        <span className="block text-[10px] text-[#8C939C]">MATERIALS</span>
                        <span className="text-[#E8F0F5]">
                          ${Number(selectedOrder.material_cost).toLocaleString()}
                        </span>
                      </div>
                      <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-2.5">
                        <span className="block text-[10px] text-[#8C939C]">OVERHEAD</span>
                        <span className="text-[#E8F0F5]">
                          ${Number(selectedOrder.labor_overhead).toLocaleString()}
                        </span>
                      </div>
                      <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-2.5">
                        <span className="block text-[10px] text-[#8C939C]">NET MARGIN</span>
                        <span className="text-[#8FD4B0]">
                          ${Number(selectedOrder.net_margin).toLocaleString()}
                        </span>
                      </div>
                    </div>
                  </div>

                  {canManage && (
                    <div className="flex flex-wrap gap-2 pt-1">
                      {selectedOrder.status === 'Pending' && (
                        <>
                          <button
                            type="button"
                            onClick={() => openConsumeModal(selectedOrder)}
                            className="flex-1 rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-3 py-2.5 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D]"
                          >
                            Allocate &amp; Consume BOM Materials
                          </button>
                          <button
                            type="button"
                            onClick={() => handleStatusChange(selectedOrder, 'Cancelled')}
                            className="rounded-[2px] border border-[#B85C5C]/50 bg-[#B85C5C]/10 px-3 py-2.5 font-mono text-xs uppercase text-[#E59898]"
                          >
                            Cancel
                          </button>
                        </>
                      )}
                      {selectedOrder.status === 'In Production' && (
                        <button
                          type="button"
                          onClick={() => handleStatusChange(selectedOrder, 'Completed')}
                          className="w-full rounded-[2px] border border-[#4F9A76] bg-[#4F9A76]/15 py-2.5 font-mono text-xs uppercase tracking-wider text-[#8FD4B0] hover:bg-[#4F9A76]/25"
                        >
                          Complete Order &amp; Settle Revenue
                        </button>
                      )}
                    </div>
                  )}
                </div>
              ) : (
                <p className="font-mono text-xs text-[#8C939C]">
                  Select an order to inspect details.
                </p>
              )}
            </div>
          </div>
        </>
      )}

      <HudModal
        isOpen={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Create Production Work Order"
        subtitle="Creates a Pending work order in PostgreSQL"
      >
        <form onSubmit={handleCreateOrder} className="space-y-3">
          <input
            type="text"
            required
            placeholder="Client / Fleet Partner Name"
            value={draft.customer_name}
            onChange={(e) => setDraft({ ...draft, customer_name: e.target.value })}
            className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
          />
          <input
            type="text"
            required
            placeholder="Assembly Product Name (e.g. EV-800 Axle Assembly)"
            value={draft.product_name}
            onChange={(e) => setDraft({ ...draft, product_name: e.target.value })}
            className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
          />
          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase text-[#8C939C]">
                Order Qty
              </label>
              <input
                type="number"
                min="1"
                value={draft.quantity}
                onChange={(e) => setDraft({ ...draft, quantity: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase text-[#8C939C]">
                Unit Price ($)
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={draft.unit_price}
                onChange={(e) => setDraft({ ...draft, unit_price: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase text-[#8C939C]">
                Labor Overhead ($)
              </label>
              <input
                type="number"
                step="0.01"
                min="0"
                value={draft.labor_overhead}
                onChange={(e) => setDraft({ ...draft, labor_overhead: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
          </div>
          {modalError && <p className="font-mono text-xs text-[#E59898]">{modalError}</p>}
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
              {submitting ? 'Creating...' : 'Create Order'}
            </button>
          </div>
        </form>
      </HudModal>

      <HudModal
        isOpen={Boolean(consumeOrder)}
        onClose={() => setConsumeOrder(null)}
        title={`BOM Consumption // ${consumeOrder?.order_number || ''}`}
        subtitle="Single-transaction stock check, deduction, movement log, and financial posting"
      >
        <form onSubmit={handleConsumeSubmit} className="space-y-3">
          {bomRows.map((row, idx) => (
            <div key={idx} className="grid grid-cols-12 gap-2">
              <select
                value={row.inventory_id}
                onChange={(e) => {
                  const next = [...bomRows]
                  next[idx].inventory_id = e.target.value
                  setBomRows(next)
                }}
                className="hud-control col-span-8 rounded-[2px] px-2.5 py-2 text-xs"
              >
                {inventory.map((i) => (
                  <option key={i.id} value={i.id}>
                    {i.sku} — {i.name} ({i.quantity} {i.unit} avail)
                  </option>
                ))}
              </select>
              <input
                type="number"
                min="1"
                value={row.quantity_used}
                onChange={(e) => {
                  const next = [...bomRows]
                  next[idx].quantity_used = e.target.value
                  setBomRows(next)
                }}
                className="hud-control col-span-4 rounded-[2px] px-2.5 py-2 text-xs"
              />
            </div>
          ))}

          {inventory.length > 0 && (
            <button
              type="button"
              onClick={() =>
                setBomRows([...bomRows, { inventory_id: inventory[0].id, quantity_used: 1 }])
              }
              className="rounded-[2px] border border-[#3A434D] bg-[#15181A] px-3 py-1.5 font-mono text-[11px] text-[#BFD5E8]"
            >
              + Add BOM Material Line
            </button>
          )}

          {modalError && <p className="font-mono text-xs text-[#E59898]">{modalError}</p>}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setConsumeOrder(null)}
              className="rounded-[2px] border border-[#3A434D] bg-[#15181A] px-4 py-2 font-mono text-xs text-[#8C939C]"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting || bomRows.length === 0}
              className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs text-[#E8F0F5]"
            >
              {submitting ? 'Executing TX...' : 'Confirm & Deduct Stock'}
            </button>
          </div>
        </form>
      </HudModal>
    </section>
  )
}
