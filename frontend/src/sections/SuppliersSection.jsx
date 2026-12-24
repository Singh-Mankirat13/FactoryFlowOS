import React, { useEffect, useMemo, useState } from 'react'
import { HudSectionHeader } from '../components/HudSectionHeader'
import { HudModal } from '../components/HudModal'
import { StatusBadge } from '../components/StatusBadge'
import { AuthPromptState } from '../components/AuthPromptState'
import { PlusIcon, SearchIcon } from '../components/HudIcons'
import { suppliersApi } from '../services/api'

export function SuppliersSection({
  user,
  suppliers,
  inventory,
  loading,
  error,
  onRefresh,
  onNotify,
  onOpenAuth,
}) {
  const [search, setSearch] = useState('')
  const [selectedId, setSelectedId] = useState('')
  const [compareIds, setCompareIds] = useState([])
  const [compareRows, setCompareRows] = useState([])

  const [modalOpen, setModalOpen] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [formError, setFormError] = useState('')
  const [draft, setDraft] = useState({
    code: '',
    name: '',
    region: '',
    contact_name: '',
    contact_email: '',
    contact_phone: '',
    lead_time_days: 7,
    payment_terms: 'Net 30',
  })

  const [productModalOpen, setProductModalOpen] = useState(false)
  const [productDraft, setProductDraft] = useState({
    inventory_id: '',
    supplier_sku: '',
    unit_price: '100.00',
    min_order_qty: 5,
  })

  const canManage = user && ['Owner', 'Administrator', 'Manager'].includes(user.role)

  useEffect(() => {
    if (suppliers.length > 0) {
      if (!selectedId || !suppliers.some((s) => s.id === selectedId)) {
        setSelectedId(suppliers[0].id)
      }
      if (compareIds.length === 0) {
        setCompareIds(suppliers.slice(0, 2).map((s) => s.id))
      }
    }
  }, [suppliers])

  useEffect(() => {
    if (!user || compareIds.length === 0) {
      setCompareRows([])
      return
    }
    suppliersApi
      .compare(compareIds)
      .then(setCompareRows)
      .catch(() => {})
  }, [user, compareIds, suppliers])

  const filteredSuppliers = useMemo(() => {
    const q = search.trim().toLowerCase()
    if (!q) return suppliers
    return suppliers.filter(
      (s) =>
        s.name.toLowerCase().includes(q) ||
        s.region.toLowerCase().includes(q) ||
        s.code.toLowerCase().includes(q) ||
        s.products.some(
          (p) => p.part_name.toLowerCase().includes(q) || p.inventory_sku.toLowerCase().includes(q),
        ),
    )
  }, [suppliers, search])

  const activeSupplier =
    suppliers.find((s) => s.id === selectedId) || filteredSuppliers[0] || null

  const toggleCompare = (id) => {
    setCompareIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev.slice(-2), id],
    )
  }

  const handleCreate = async (e) => {
    e.preventDefault()
    setFormError('')
    setSubmitting(true)
    try {
      await suppliersApi.create({
        ...draft,
        lead_time_days: Number(draft.lead_time_days),
      })
      onNotify('success', `Onboarded supplier ${draft.name}.`)
      setModalOpen(false)
      setDraft({
        code: '',
        name: '',
        region: '',
        contact_name: '',
        contact_email: '',
        contact_phone: '',
        lead_time_days: 7,
        payment_terms: 'Net 30',
      })
      await onRefresh()
    } catch (err) {
      setFormError(err.message || 'Failed to create supplier.')
    } finally {
      setSubmitting(false)
    }
  }

  const handleLinkProduct = async (e) => {
    e.preventDefault()
    if (!activeSupplier) return
    setFormError('')
    setSubmitting(true)
    try {
      await suppliersApi.addProduct(activeSupplier.id, {
        inventory_id: productDraft.inventory_id,
        supplier_sku: productDraft.supplier_sku,
        unit_price: Number(productDraft.unit_price),
        min_order_qty: Number(productDraft.min_order_qty),
      })
      onNotify('success', `Linked SKU quote to ${activeSupplier.name}.`)
      setProductModalOpen(false)
      await onRefresh()
    } catch (err) {
      setFormError(err.message || 'Failed to link supplier SKU.')
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <section id="suppliers" className="border-t border-[#3A434D]/60 bg-[#15181A]/40">
      <div className="mx-auto max-w-[1440px] scroll-mt-16 px-4 py-14 sm:px-6">
        <HudSectionHeader
          code="DEPT // 02"
          title="Suppliers & Procurement Network"
          subtitle="Vendor profiles, supplied component pricing history, delivery lead times, and side-by-side SLA comparison."
          badgeText={user ? 'POSTGRESQL LIVE' : undefined}
          action={
            canManage ? (
              <button
                type="button"
                onClick={() => {
                  setFormError('')
                  setModalOpen(true)
                }}
                className="inline-flex items-center gap-2 rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D]"
              >
                <PlusIcon className="h-3.5 w-3.5" />
                Onboard Supplier
              </button>
            ) : null
          }
        />

        {!user ? (
          <AuthPromptState department="SUPPLIERS" onOpenAuth={onOpenAuth} />
        ) : error ? (
          <div className="rounded-[3px] border border-[#B85C5C]/60 bg-[#B85C5C]/10 p-5 font-mono text-xs text-[#E59898]">
            Error loading suppliers: {error}
          </div>
        ) : (
          <div className="grid gap-6 lg:grid-cols-12">
            <div className="space-y-3 lg:col-span-5">
              <div className="relative">
                <SearchIcon className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#8C939C]" />
                <input
                  type="text"
                  value={search}
                  onChange={(e) => setSearch(e.target.value)}
                  placeholder="Filter supplier, region, or part SKU..."
                  className="hud-control w-full rounded-[2px] py-2 pl-9 pr-3 text-xs placeholder:text-[#8C939C] focus:border-[#BFD5E8] focus:outline-none"
                />
              </div>

              {loading ? (
                <div className="hud-panel rounded-[3px] p-6 font-mono text-xs text-[#8C939C]">
                  Loading supplier directory...
                </div>
              ) : filteredSuppliers.length === 0 ? (
                <div className="hud-panel rounded-[3px] p-6 font-mono text-xs text-[#8C939C]">
                  No suppliers match "{search}".
                </div>
              ) : (
                <div className="space-y-2.5">
                  {filteredSuppliers.map((sup) => {
                    const isSelected = activeSupplier?.id === sup.id
                    const isCompared = compareIds.includes(sup.id)
                    return (
                      <div
                        key={sup.id}
                        onClick={() => setSelectedId(sup.id)}
                        role="button"
                        tabIndex={0}
                        onKeyDown={(e) => e.key === 'Enter' && setSelectedId(sup.id)}
                        className={`hud-panel cursor-pointer rounded-[3px] p-4 transition ${
                          isSelected ? 'border-[#BFD5E8]' : 'hover:border-[#627383]'
                        }`}
                      >
                        <div className="flex items-start justify-between gap-2">
                          <div>
                            <span className="font-mono text-[11px] text-[#BFD5E8]">{sup.code}</span>
                            <h3 className="mt-0.5 text-sm font-semibold text-[#E8F0F5]">
                              {sup.name}
                            </h3>
                            <p className="text-xs text-[#8C939C]">
                              {sup.region} · Lead {sup.lead_time_days}d · {sup.payment_terms}
                            </p>
                          </div>
                          <StatusBadge
                            label={sup.status}
                            variant={sup.status === 'Preferred' ? 'healthy' : 'info'}
                          />
                        </div>
                        <div className="mt-3 flex items-center justify-between border-t border-[#3A434D]/60 pt-2.5 font-mono text-[11px]">
                          <span className="text-[#8C939C]">
                            OTD {sup.on_time_rate}% · Defect {sup.defect_rate}%
                          </span>
                          <button
                            type="button"
                            onClick={(e) => {
                              e.stopPropagation()
                              toggleCompare(sup.id)
                            }}
                            className={`rounded-[2px] border px-2 py-0.5 ${
                              isCompared
                                ? 'border-[#BFD5E8] bg-[#2C3239] text-[#BFD5E8]'
                                : 'border-[#3A434D] text-[#8C939C] hover:text-[#E8F0F5]'
                            }`}
                          >
                            {isCompared ? 'In Compare' : '+ Compare'}
                          </button>
                        </div>
                      </div>
                    )
                  })}
                </div>
              )}
            </div>

            <div className="space-y-6 lg:col-span-7">
              {activeSupplier && (
                <div className="hud-panel rounded-[3px] p-5">
                  <div className="flex flex-wrap items-start justify-between gap-3 border-b border-[#3A434D] pb-4">
                    <div>
                      <p className="font-mono text-[11px] tracking-wider text-[#BFD5E8]">
                        VENDOR PROFILE // {activeSupplier.code}
                      </p>
                      <h3 className="mt-1 text-xl font-semibold text-[#E8F0F5]">
                        {activeSupplier.name}
                      </h3>
                    </div>
                    <div className="flex items-center gap-2">
                      {canManage && inventory.length > 0 && (
                        <button
                          type="button"
                          onClick={() => {
                            setFormError('')
                            setProductDraft({
                              inventory_id: inventory[0].id,
                              supplier_sku: '',
                              unit_price: '100.00',
                              min_order_qty: 5,
                            })
                            setProductModalOpen(true)
                          }}
                          className="rounded-[2px] border border-[#4F5964] bg-[#2C3239] px-2.5 py-1 font-mono text-[11px] text-[#BFD5E8] hover:border-[#BFD5E8]"
                        >
                          + Link SKU Quote
                        </button>
                      )}
                      <StatusBadge label={`SLA ${activeSupplier.on_time_rate}%`} variant="healthy" />
                    </div>
                  </div>

                  <div className="mt-4 grid gap-4 sm:grid-cols-3">
                    <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3">
                      <p className="font-mono text-[10px] uppercase text-[#8C939C]">
                        Primary Contact
                      </p>
                      <p className="mt-1 text-sm font-medium text-[#E8F0F5]">
                        {activeSupplier.contact_name}
                      </p>
                      <p className="mt-0.5 break-all font-mono text-[11px] text-[#BFD5E8]">
                        {activeSupplier.contact_email}
                      </p>
                    </div>
                    <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3">
                      <p className="font-mono text-[10px] uppercase text-[#8C939C]">
                        Dispatch &amp; Lead
                      </p>
                      <p className="mt-1 font-mono text-sm text-[#E8F0F5]">
                        {activeSupplier.lead_time_days} Business Days
                      </p>
                      <p className="mt-0.5 font-mono text-[11px] text-[#8C939C]">
                        {activeSupplier.contact_phone || 'N/A'}
                      </p>
                    </div>
                    <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3">
                      <p className="font-mono text-[10px] uppercase text-[#8C939C]">
                        Commercial Terms
                      </p>
                      <p className="mt-1 font-mono text-sm text-[#E8F0F5]">
                        {activeSupplier.payment_terms}
                      </p>
                      <p className="mt-0.5 font-mono text-[11px] text-[#8FD4B0]">
                        Defect Rate {activeSupplier.defect_rate}%
                      </p>
                    </div>
                  </div>

                  <div className="mt-5">
                    <h4 className="mb-2.5 font-mono text-xs uppercase tracking-wider text-[#BFD5E8]">
                      Supplied Components &amp; Price History
                    </h4>
                    <div className="overflow-x-auto">
                      <table className="w-full border-collapse text-left text-xs">
                        <thead>
                          <tr className="border-b border-[#3A434D] font-mono text-[10px] uppercase text-[#8C939C]">
                            <th className="py-2 pr-3">SKU</th>
                            <th className="py-2 pr-3">Material</th>
                            <th className="py-2 pr-3">Unit Price</th>
                            <th className="py-2 pr-3">MOQ</th>
                            <th className="py-2">Quote History</th>
                          </tr>
                        </thead>
                        <tbody className="divide-y divide-[#3A434D]/50">
                          {activeSupplier.products.map((prod) => (
                            <tr key={prod.id}>
                              <td className="py-2.5 pr-3 font-mono text-[#BFD5E8]">
                                {prod.inventory_sku}
                              </td>
                              <td className="py-2.5 pr-3 text-[#E8F0F5]">{prod.part_name}</td>
                              <td className="py-2.5 pr-3 font-mono text-[#E8F0F5]">
                                ${Number(prod.unit_price).toFixed(2)}
                              </td>
                              <td className="py-2.5 pr-3 font-mono text-[#8C939C]">
                                {prod.min_order_qty}
                              </td>
                              <td className="py-2.5 font-mono text-[#8C939C]">
                                {prod.price_history
                                  .map((p) => `$${Number(p.unit_price).toFixed(0)}`)
                                  .join(' → ')}
                              </td>
                            </tr>
                          ))}
                          {activeSupplier.products.length === 0 && (
                            <tr>
                              <td colSpan={5} className="py-4 font-mono text-[#8C939C]">
                                No SKU offerings linked to this supplier yet.
                              </td>
                            </tr>
                          )}
                        </tbody>
                      </table>
                    </div>
                  </div>
                </div>
              )}

              <div className="hud-panel rounded-[3px] p-5">
                <div className="mb-3 flex items-center justify-between">
                  <h4 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                    Side-By-Side Vendor Comparison ({compareRows.length} Selected)
                  </h4>
                  <span className="font-mono text-[11px] text-[#8C939C]">
                    Live /suppliers/compare API
                  </span>
                </div>
                {compareRows.length > 0 ? (
                  <div className="overflow-x-auto">
                    <table className="w-full border-collapse text-left text-xs">
                      <thead>
                        <tr className="border-b border-[#3A434D] font-mono text-[10px] uppercase text-[#8C939C]">
                          <th className="py-2 pr-3">Metric</th>
                          {compareRows.map((sup) => (
                            <th key={sup.supplier_id} className="py-2 pr-3 text-[#BFD5E8]">
                              {sup.name}
                            </th>
                          ))}
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#3A434D]/50 font-mono">
                        <tr>
                          <td className="py-2 pr-3 text-[#8C939C]">Lead Time</td>
                          {compareRows.map((s) => (
                            <td key={s.supplier_id} className="py-2 pr-3 text-[#E8F0F5]">
                              {s.lead_time_days} days
                            </td>
                          ))}
                        </tr>
                        <tr>
                          <td className="py-2 pr-3 text-[#8C939C]">On-Time Delivery</td>
                          {compareRows.map((s) => (
                            <td key={s.supplier_id} className="py-2 pr-3 text-[#8FD4B0]">
                              {s.on_time_rate}%
                            </td>
                          ))}
                        </tr>
                        <tr>
                          <td className="py-2 pr-3 text-[#8C939C]">Defect Rate</td>
                          {compareRows.map((s) => (
                            <td key={s.supplier_id} className="py-2 pr-3 text-[#E5C17B]">
                              {s.defect_rate}%
                            </td>
                          ))}
                        </tr>
                        <tr>
                          <td className="py-2 pr-3 text-[#8C939C]">Payment Terms</td>
                          {compareRows.map((s) => (
                            <td key={s.supplier_id} className="py-2 pr-3 text-[#E8F0F5]">
                              {s.payment_terms}
                            </td>
                          ))}
                        </tr>
                      </tbody>
                    </table>
                  </div>
                ) : (
                  <p className="font-mono text-xs text-[#8C939C]">
                    Select suppliers with "+ Compare" to evaluate SLAs side by side.
                  </p>
                )}
              </div>
            </div>
          </div>
        )}
      </div>

      <HudModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Onboard New Supplier"
        subtitle="Persisted to PostgreSQL suppliers catalog"
      >
        <form onSubmit={handleCreate} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              type="text"
              required
              placeholder="Supplier Code (e.g. SUP-BOSCH-05)"
              value={draft.code}
              onChange={(e) => setDraft({ ...draft, code: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
            <input
              type="text"
              required
              placeholder="Region (e.g. Munich, DE)"
              value={draft.region}
              onChange={(e) => setDraft({ ...draft, region: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
          </div>
          <input
            type="text"
            required
            placeholder="Company Legal Name"
            value={draft.name}
            onChange={(e) => setDraft({ ...draft, name: e.target.value })}
            className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              type="text"
              required
              placeholder="Contact Name"
              value={draft.contact_name}
              onChange={(e) => setDraft({ ...draft, contact_name: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
            <input
              type="email"
              required
              placeholder="Contact Email"
              value={draft.contact_email}
              onChange={(e) => setDraft({ ...draft, contact_email: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              type="number"
              min="0"
              placeholder="Lead Time (Days)"
              value={draft.lead_time_days}
              onChange={(e) => setDraft({ ...draft, lead_time_days: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
            <input
              type="text"
              placeholder="Payment Terms"
              value={draft.payment_terms}
              onChange={(e) => setDraft({ ...draft, payment_terms: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
          </div>
          {formError && <p className="font-mono text-xs text-[#E59898]">{formError}</p>}
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setModalOpen(false)}
              className="rounded-[2px] border border-[#3A434D] bg-[#15181A] px-4 py-2 font-mono text-xs text-[#8C939C]"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs text-[#E8F0F5]"
            >
              {submitting ? 'Saving...' : 'Add Supplier'}
            </button>
          </div>
        </form>
      </HudModal>

      <HudModal
        isOpen={productModalOpen}
        onClose={() => setProductModalOpen(false)}
        title={`Link SKU Quote // ${activeSupplier?.code || ''}`}
        subtitle="Creates SupplierProduct offering and initial price history record"
      >
        <form onSubmit={handleLinkProduct} className="space-y-3">
          <div>
            <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
              Workshop SKU
            </label>
            <select
              value={productDraft.inventory_id}
              onChange={(e) => setProductDraft({ ...productDraft, inventory_id: e.target.value })}
              className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
            >
              {inventory.map((i) => (
                <option key={i.id} value={i.id}>
                  {i.sku} — {i.name}
                </option>
              ))}
            </select>
          </div>
          <div className="grid gap-3 sm:grid-cols-3">
            <input
              type="text"
              required
              placeholder="Supplier SKU"
              value={productDraft.supplier_sku}
              onChange={(e) => setProductDraft({ ...productDraft, supplier_sku: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
            <input
              type="number"
              step="0.01"
              min="0"
              placeholder="Unit Price ($)"
              value={productDraft.unit_price}
              onChange={(e) => setProductDraft({ ...productDraft, unit_price: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
            <input
              type="number"
              min="1"
              placeholder="MOQ"
              value={productDraft.min_order_qty}
              onChange={(e) => setProductDraft({ ...productDraft, min_order_qty: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
          </div>
          {formError && <p className="font-mono text-xs text-[#E59898]">{formError}</p>}
          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setProductModalOpen(false)}
              className="rounded-[2px] border border-[#3A434D] bg-[#15181A] px-4 py-2 font-mono text-xs text-[#8C939C]"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={submitting}
              className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs text-[#E8F0F5]"
            >
              {submitting ? 'Linking...' : 'Save Quote'}
            </button>
          </div>
        </form>
      </HudModal>
    </section>
  )
}
