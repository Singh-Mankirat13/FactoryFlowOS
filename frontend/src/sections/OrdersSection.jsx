import React, { useMemo, useState } from 'react'
import { HudSectionHeader } from '../components/HudSectionHeader'
import { HudModal } from '../components/HudModal'
import { StatusBadge } from '../components/StatusBadge'
import { PlusIcon } from '../components/HudIcons'

function orderStatusVariant(status) {
  if (status === 'Completed') return 'healthy'
  if (status === 'In Production') return 'info'
  if (status === 'Pending') return 'low'
  return 'critical'
}

export function OrdersSection({
  orders,
  inventory,
  financials,
  onCreateOrder,
  onConsumeMaterials,
  isDevData = true,
}) {
  const [statusFilter, setStatusFilter] = useState('All')
  const [selectedOrderId, setSelectedOrderId] = useState(orders[0]?.id || '')
  const [createOpen, setCreateOpen] = useState(false)
  const [draft, setDraft] = useState({
    customer: '',
    productName: '',
    qty: 2,
    unitPrice: 7500,
    skuId: inventory[0]?.id || '',
    consumeQty: 2,
  })
  const [orderNotice, setOrderNotice] = useState('')

  const filteredOrders = useMemo(() => {
    if (statusFilter === 'All') return orders
    return orders.filter((o) => o.status === statusFilter)
  }, [orders, statusFilter])

  const selectedOrder =
    orders.find((o) => o.id === selectedOrderId) || filteredOrders[0] || null

  const grossProfit = financials.monthlyRevenue - financials.monthlyExpenses

  const handleCreateOrder = (e) => {
    e.preventDefault()
    if (!draft.customer.trim() || !draft.productName.trim()) return
    const qty = Math.max(1, Number(draft.qty))
    const unitPrice = Math.max(1, Number(draft.unitPrice))
    const invItem = inventory.find((i) => i.id === draft.skuId)
    const consumeQty = Math.max(1, Number(draft.consumeQty))
    const materialCost = invItem ? invItem.unitCost * consumeQty : 0
    onCreateOrder({
      customer: draft.customer,
      productName: draft.productName,
      qty,
      unitPrice,
      revenue: qty * unitPrice,
      materialCost,
      laborOverhead: Math.round(qty * unitPrice * 0.14),
      plannedSku: invItem ? { id: invItem.id, sku: invItem.sku, name: invItem.name, qty: consumeQty, unitCost: invItem.unitCost } : null,
    })
    setCreateOpen(false)
    setOrderNotice('Production order created in Pending status.')
  }

  const handleTriggerConsumption = (order) => {
    const result = onConsumeMaterials(order.id)
    setOrderNotice(result.message)
  }

  return (
    <section id="orders" className="mx-auto max-w-[1440px] scroll-mt-16 px-4 py-14 sm:px-6">
      <HudSectionHeader
        code="DEPT // 03"
        title="Orders, Material Consumption & Financial Ledger"
        subtitle="Track work orders from intake to completion, deduct workshop BOM materials atomically, and monitor P&L and liquidity."
        isDevData={isDevData}
        action={
          <button
            type="button"
            onClick={() => setCreateOpen(true)}
            className="inline-flex items-center gap-2 rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D]"
          >
            <PlusIcon className="h-3.5 w-3.5" />
            New Work Order
          </button>
        }
      />

      {/* Financial Ledger Summary */}
      <div className="mb-6 grid gap-3 sm:grid-cols-2 lg:grid-cols-6">
        <div className="hud-panel rounded-[3px] p-3.5">
          <p className="font-mono text-[10px] uppercase text-[#8C939C]">Revenue (MTD)</p>
          <p className="mt-1.5 font-mono text-lg text-[#BFD5E8]">
            ${financials.monthlyRevenue.toLocaleString()}
          </p>
        </div>
        <div className="hud-panel rounded-[3px] p-3.5">
          <p className="font-mono text-[10px] uppercase text-[#8C939C]">Expenses (MTD)</p>
          <p className="mt-1.5 font-mono text-lg text-[#E5C17B]">
            ${financials.monthlyExpenses.toLocaleString()}
          </p>
        </div>
        <div className="hud-panel rounded-[3px] p-3.5">
          <p className="font-mono text-[10px] uppercase text-[#8C939C]">Operating Profit</p>
          <p className="mt-1.5 font-mono text-lg text-[#8FD4B0]">
            ${grossProfit.toLocaleString()}
          </p>
        </div>
        <div className="hud-panel rounded-[3px] p-3.5">
          <p className="font-mono text-[10px] uppercase text-[#8C939C]">Cash Balance</p>
          <p className="mt-1.5 font-mono text-lg text-[#E8F0F5]">
            ${financials.cashBalance.toLocaleString()}
          </p>
        </div>
        <div className="hud-panel rounded-[3px] p-3.5">
          <p className="font-mono text-[10px] uppercase text-[#8C939C]">Receivables</p>
          <p className="mt-1.5 font-mono text-lg text-[#BFD5E8]">
            ${financials.receivables.toLocaleString()}
          </p>
        </div>
        <div className="hud-panel rounded-[3px] p-3.5">
          <p className="font-mono text-[10px] uppercase text-[#8C939C]">Payables</p>
          <p className="mt-1.5 font-mono text-lg text-[#E59898]">
            ${financials.payables.toLocaleString()}
          </p>
        </div>
      </div>

      {orderNotice && (
        <div className="mb-4 rounded-[2px] border border-[#5B84B1]/50 bg-[#5B84B1]/10 px-4 py-2.5 font-mono text-xs text-[#BFD5E8]">
          {orderNotice}
        </div>
      )}

      {/* Filter Tabs */}
      <div className="mb-4 flex flex-wrap gap-2">
        {['All', 'Pending', 'In Production', 'Completed'].map((st) => (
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
        {/* Orders History Table */}
        <div className="hud-panel overflow-x-auto rounded-[3px] lg:col-span-7">
          <table className="w-full min-w-[620px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#3A434D] bg-[#15181A] font-mono text-[10px] uppercase tracking-wider text-[#8C939C]">
                <th className="px-4 py-3">Order ID</th>
                <th className="px-4 py-3">Client / Assembly</th>
                <th className="px-4 py-3">Revenue</th>
                <th className="px-4 py-3">Prod. Cost</th>
                <th className="px-4 py-3">Status</th>
                <th className="px-4 py-3">Updated</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#3A434D]/60">
              {filteredOrders.map((order) => {
                const isSelected = selectedOrder?.id === order.id
                const totalProdCost = order.materialCost + order.laborOverhead
                return (
                  <tr
                    key={order.id}
                    onClick={() => setSelectedOrderId(order.id)}
                    className={`cursor-pointer transition ${
                      isSelected ? 'bg-[#2C3239]/70' : 'hover:bg-[#1D2126]/70'
                    }`}
                  >
                    <td className="px-4 py-3 font-mono text-[#BFD5E8]">{order.id}</td>
                    <td className="px-4 py-3">
                      <p className="font-medium text-[#E8F0F5]">{order.customer}</p>
                      <p className="text-[#8C939C]">{order.productSummary}</p>
                    </td>
                    <td className="px-4 py-3 font-mono text-[#E8F0F5]">
                      ${order.revenue.toLocaleString()}
                    </td>
                    <td className="px-4 py-3 font-mono text-[#E5C17B]">
                      ${totalProdCost.toLocaleString()}
                    </td>
                    <td className="px-4 py-3">
                      <StatusBadge label={order.status} variant={orderStatusVariant(order.status)} />
                    </td>
                    <td className="px-4 py-3 font-mono text-[11px] text-[#8C939C]">
                      {order.updatedAt}
                    </td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>

        {/* Order Detail & Material Consumption Inspector */}
        <div className="hud-panel rounded-[3px] p-5 lg:col-span-5">
          {selectedOrder ? (
            <div className="space-y-4">
              <div className="flex items-start justify-between border-b border-[#3A434D] pb-3">
                <div>
                  <span className="font-mono text-[11px] text-[#BFD5E8]">{selectedOrder.id}</span>
                  <h3 className="mt-1 text-base font-semibold text-[#E8F0F5]">
                    {selectedOrder.customer}
                  </h3>
                  <p className="font-mono text-[11px] text-[#8C939C]">
                    Created {selectedOrder.createdAt}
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
                  {selectedOrder.items.map((item, idx) => (
                    <div
                      key={`${item.product}-${idx}`}
                      className="flex items-center justify-between rounded-[2px] border border-[#3A434D] bg-[#15181A] px-3 py-2 text-xs"
                    >
                      <span className="text-[#E8F0F5]">
                        {item.qty}× {item.product}
                      </span>
                      <span className="font-mono text-[#BFD5E8]">
                        ${(item.qty * item.unitPrice).toLocaleString()}
                      </span>
                    </div>
                  ))}
                </div>
              </div>

              <div>
                <h4 className="mb-2 font-mono text-[11px] uppercase tracking-wider text-[#BFD5E8]">
                  Material Consumption &amp; Production Cost
                </h4>
                {selectedOrder.materialsConsumed.length > 0 ? (
                  <div className="space-y-1.5">
                    {selectedOrder.materialsConsumed.map((mat) => (
                      <div
                        key={mat.sku}
                        className="flex items-center justify-between rounded-[2px] border border-[#3A434D] bg-[#15181A] px-3 py-2 text-xs"
                      >
                        <div>
                          <span className="font-mono text-[#BFD5E8]">{mat.sku}</span>
                          <span className="ml-2 text-[#E8F0F5]">{mat.name}</span>
                        </div>
                        <span className="font-mono text-[#E5C17B]">
                          -{mat.qty} (${(mat.qty * mat.unitCost).toLocaleString()})
                        </span>
                      </div>
                    ))}
                  </div>
                ) : (
                  <p className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3 font-mono text-xs text-[#8C939C]">
                    No inventory consumed yet. Trigger material allocation to deduct stock atomically.
                  </p>
                )}

                <div className="mt-3 grid grid-cols-3 gap-2 font-mono text-xs">
                  <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-2.5">
                    <span className="block text-[10px] text-[#8C939C]">MATERIALS</span>
                    <span className="text-[#E8F0F5]">
                      ${selectedOrder.materialCost.toLocaleString()}
                    </span>
                  </div>
                  <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-2.5">
                    <span className="block text-[10px] text-[#8C939C]">OVERHEAD</span>
                    <span className="text-[#E8F0F5]">
                      ${selectedOrder.laborOverhead.toLocaleString()}
                    </span>
                  </div>
                  <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-2.5">
                    <span className="block text-[10px] text-[#8C939C]">NET MARGIN</span>
                    <span className="text-[#8FD4B0]">
                      $
                      {(
                        selectedOrder.revenue -
                        selectedOrder.materialCost -
                        selectedOrder.laborOverhead
                      ).toLocaleString()}
                    </span>
                  </div>
                </div>
              </div>

              {selectedOrder.status === 'Pending' && (
                <button
                  type="button"
                  onClick={() => handleTriggerConsumption(selectedOrder)}
                  className="w-full rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] py-2.5 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D]"
                >
                  Allocate &amp; Consume BOM Materials
                </button>
              )}
            </div>
          ) : (
            <p className="font-mono text-xs text-[#8C939C]">Select an order to inspect details.</p>
          )}
        </div>
      </div>

      <HudModal
        isOpen={createOpen}
        onClose={() => setCreateOpen(false)}
        title="Create Production Work Order"
        subtitle="Simulates order creation in local Phase 2 preview"
      >
        <form onSubmit={handleCreateOrder} className="space-y-3">
          <input
            type="text"
            placeholder="Client / Fleet Partner Name"
            value={draft.customer}
            onChange={(e) => setDraft({ ...draft, customer: e.target.value })}
            className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
          />
          <input
            type="text"
            placeholder="Assembly Product Name (e.g. EV-800 Axle Assembly)"
            value={draft.productName}
            onChange={(e) => setDraft({ ...draft, productName: e.target.value })}
            className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase text-[#8C939C]">
                Order Qty
              </label>
              <input
                type="number"
                min="1"
                value={draft.qty}
                onChange={(e) => setDraft({ ...draft, qty: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase text-[#8C939C]">
                Unit Sale Price ($)
              </label>
              <input
                type="number"
                min="1"
                value={draft.unitPrice}
                onChange={(e) => setDraft({ ...draft, unitPrice: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase text-[#8C939C]">
                Primary BOM Component
              </label>
              <select
                value={draft.skuId}
                onChange={(e) => setDraft({ ...draft, skuId: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              >
                {inventory.map((i) => (
                  <option key={i.id} value={i.id}>
                    {i.sku} ({i.quantity} avail)
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block font-mono text-[10px] uppercase text-[#8C939C]">
                Material Qty Needed
              </label>
              <input
                type="number"
                min="1"
                value={draft.consumeQty}
                onChange={(e) => setDraft({ ...draft, consumeQty: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
          </div>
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
              className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs text-[#E8F0F5]"
            >
              Create Order
            </button>
          </div>
        </form>
      </HudModal>
    </section>
  )
}
