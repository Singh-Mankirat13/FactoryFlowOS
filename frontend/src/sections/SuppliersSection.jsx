import React, { useMemo, useState } from 'react'
import { HudSectionHeader } from '../components/HudSectionHeader'
import { HudModal } from '../components/HudModal'
import { StatusBadge } from '../components/StatusBadge'
import { PlusIcon, SearchIcon } from '../components/HudIcons'

export function SuppliersSection({ suppliers, onAddSupplier, isDevData = true }) {
  const [search, setSearch] = useState('')
  const [selectedId, setSelectedId] = useState(suppliers[0]?.id || '')
  const [compareIds, setCompareIds] = useState(() => suppliers.slice(0, 2).map((s) => s.id))
  const [modalOpen, setModalOpen] = useState(false)
  const [draft, setDraft] = useState({
    name: '',
    code: '',
    region: '',
    contactName: '',
    email: '',
    phone: '',
    leadTimeDays: 7,
    paymentTerms: 'Net 30',
  })

  const filteredSuppliers = useMemo(() => {
    const q = search.trim().toLowerCase()
    if (!q) return suppliers
    return suppliers.filter(
      (s) =>
        s.name.toLowerCase().includes(q) ||
        s.region.toLowerCase().includes(q) ||
        s.products.some((p) => p.partName.toLowerCase().includes(q) || p.sku.toLowerCase().includes(q)),
    )
  }, [suppliers, search])

  const activeSupplier =
    suppliers.find((s) => s.id === selectedId) || filteredSuppliers[0] || null

  const toggleCompare = (id) => {
    setCompareIds((prev) =>
      prev.includes(id) ? prev.filter((item) => item !== id) : [...prev.slice(-2), id],
    )
  }

  const comparedSuppliers = suppliers.filter((s) => compareIds.includes(s.id))

  const handleCreate = (e) => {
    e.preventDefault()
    if (!draft.name.trim() || !draft.code.trim()) return
    onAddSupplier({
      ...draft,
      leadTimeDays: Number(draft.leadTimeDays),
      onTimeRate: 95.0,
      defectRate: 0.5,
      status: 'Active',
      products: [],
    })
    setModalOpen(false)
    setDraft({
      name: '',
      code: '',
      region: '',
      contactName: '',
      email: '',
      phone: '',
      leadTimeDays: 7,
      paymentTerms: 'Net 30',
    })
  }

  return (
    <section id="suppliers" className="border-t border-[#3A434D]/60 bg-[#15181A]/40">
      <div className="mx-auto max-w-[1440px] scroll-mt-16 px-4 py-14 sm:px-6">
        <HudSectionHeader
          code="DEPT // 02"
          title="Suppliers & Procurement Network"
          subtitle="Vendor profiles, supplied component pricing trends, delivery lead times, and side-by-side SLA comparison."
          isDevData={isDevData}
          action={
            <button
              type="button"
              onClick={() => setModalOpen(true)}
              className="inline-flex items-center gap-2 rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] hover:bg-[#3A434D]"
            >
              <PlusIcon className="h-3.5 w-3.5" />
              Onboard Supplier
            </button>
          }
        />

        <div className="grid gap-6 lg:grid-cols-12">
          {/* Directory List */}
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
                        <h3 className="mt-0.5 text-sm font-semibold text-[#E8F0F5]">{sup.name}</h3>
                        <p className="text-xs text-[#8C939C]">
                          {sup.region} · Lead {sup.leadTimeDays}d · {sup.paymentTerms}
                        </p>
                      </div>
                      <StatusBadge
                        label={sup.status}
                        variant={sup.status === 'Preferred' ? 'healthy' : 'info'}
                      />
                    </div>
                    <div className="mt-3 flex items-center justify-between border-t border-[#3A434D]/60 pt-2.5 font-mono text-[11px]">
                      <span className="text-[#8C939C]">
                        OTD {sup.onTimeRate}% · Defect {sup.defectRate}%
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
          </div>

          {/* Supplier Profile + Comparison */}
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
                  <StatusBadge label={`SLA ${activeSupplier.onTimeRate}%`} variant="healthy" />
                </div>

                <div className="mt-4 grid gap-4 sm:grid-cols-3">
                  <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3">
                    <p className="font-mono text-[10px] uppercase text-[#8C939C]">Primary Contact</p>
                    <p className="mt-1 text-sm font-medium text-[#E8F0F5]">
                      {activeSupplier.contactName}
                    </p>
                    <p className="mt-0.5 font-mono text-[11px] text-[#BFD5E8]">
                      {activeSupplier.email}
                    </p>
                  </div>
                  <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3">
                    <p className="font-mono text-[10px] uppercase text-[#8C939C]">Dispatch & Lead</p>
                    <p className="mt-1 font-mono text-sm text-[#E8F0F5]">
                      {activeSupplier.leadTimeDays} Business Days
                    </p>
                    <p className="mt-0.5 font-mono text-[11px] text-[#8C939C]">
                      {activeSupplier.phone}
                    </p>
                  </div>
                  <div className="rounded-[2px] border border-[#3A434D] bg-[#15181A] p-3">
                    <p className="font-mono text-[10px] uppercase text-[#8C939C]">Commercial Terms</p>
                    <p className="mt-1 font-mono text-sm text-[#E8F0F5]">
                      {activeSupplier.paymentTerms}
                    </p>
                    <p className="mt-0.5 font-mono text-[11px] text-[#8FD4B0]">
                      Defect Rate {activeSupplier.defectRate}%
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
                          <th className="py-2">Recent Quote Trend</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-[#3A434D]/50">
                        {activeSupplier.products.map((prod) => (
                          <tr key={prod.sku}>
                            <td className="py-2.5 pr-3 font-mono text-[#BFD5E8]">{prod.sku}</td>
                            <td className="py-2.5 pr-3 text-[#E8F0F5]">{prod.partName}</td>
                            <td className="py-2.5 pr-3 font-mono text-[#E8F0F5]">
                              ${prod.unitPrice.toFixed(2)}
                            </td>
                            <td className="py-2.5 pr-3 font-mono text-[#8C939C]">
                              {prod.minOrderQty}
                            </td>
                            <td className="py-2.5 font-mono text-[#8C939C]">
                              {prod.priceTrend.map((p) => `$${p}`).join(' → ')}
                            </td>
                          </tr>
                        ))}
                        {activeSupplier.products.length === 0 && (
                          <tr>
                            <td colSpan={5} className="py-4 font-mono text-[#8C939C]">
                              No SKU catalog items mapped yet.
                            </td>
                          </tr>
                        )}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}

            {/* Comparison Matrix */}
            <div className="hud-panel rounded-[3px] p-5">
              <div className="mb-3 flex items-center justify-between">
                <h4 className="font-mono text-xs uppercase tracking-[0.16em] text-[#BFD5E8]">
                  Side-By-Side Vendor Comparison ({comparedSuppliers.length} Selected)
                </h4>
                <span className="font-mono text-[11px] text-[#8C939C]">
                  Click + Compare on any vendor card
                </span>
              </div>
              {comparedSuppliers.length > 0 ? (
                <div className="overflow-x-auto">
                  <table className="w-full border-collapse text-left text-xs">
                    <thead>
                      <tr className="border-b border-[#3A434D] font-mono text-[10px] uppercase text-[#8C939C]">
                        <th className="py-2 pr-3">Metric</th>
                        {comparedSuppliers.map((sup) => (
                          <th key={sup.id} className="py-2 pr-3 text-[#BFD5E8]">
                            {sup.name}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-[#3A434D]/50 font-mono">
                      <tr>
                        <td className="py-2 pr-3 text-[#8C939C]">Lead Time</td>
                        {comparedSuppliers.map((s) => (
                          <td key={s.id} className="py-2 pr-3 text-[#E8F0F5]">
                            {s.leadTimeDays} days
                          </td>
                        ))}
                      </tr>
                      <tr>
                        <td className="py-2 pr-3 text-[#8C939C]">On-Time Delivery</td>
                        {comparedSuppliers.map((s) => (
                          <td key={s.id} className="py-2 pr-3 text-[#8FD4B0]">
                            {s.onTimeRate}%
                          </td>
                        ))}
                      </tr>
                      <tr>
                        <td className="py-2 pr-3 text-[#8C939C]">Defect Rate</td>
                        {comparedSuppliers.map((s) => (
                          <td key={s.id} className="py-2 pr-3 text-[#E5C17B]">
                            {s.defectRate}%
                          </td>
                        ))}
                      </tr>
                      <tr>
                        <td className="py-2 pr-3 text-[#8C939C]">Payment Terms</td>
                        {comparedSuppliers.map((s) => (
                          <td key={s.id} className="py-2 pr-3 text-[#E8F0F5]">
                            {s.paymentTerms}
                          </td>
                        ))}
                      </tr>
                    </tbody>
                  </table>
                </div>
              ) : (
                <p className="font-mono text-xs text-[#8C939C]">
                  Select one or more suppliers to compare commercial terms and delivery SLAs.
                </p>
              )}
            </div>
          </div>
        </div>
      </div>

      <HudModal
        isOpen={modalOpen}
        onClose={() => setModalOpen(false)}
        title="Onboard New Supplier"
        subtitle="Creates a supplier record in the local Phase 2 preview"
      >
        <form onSubmit={handleCreate} className="space-y-3">
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              type="text"
              placeholder="Supplier Code (e.g. SUP-BOSCH-05)"
              value={draft.code}
              onChange={(e) => setDraft({ ...draft, code: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
            <input
              type="text"
              placeholder="Region (e.g. Munich, DE)"
              value={draft.region}
              onChange={(e) => setDraft({ ...draft, region: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
          </div>
          <input
            type="text"
            placeholder="Company Legal Name"
            value={draft.name}
            onChange={(e) => setDraft({ ...draft, name: e.target.value })}
            className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              type="text"
              placeholder="Contact Name"
              value={draft.contactName}
              onChange={(e) => setDraft({ ...draft, contactName: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
            <input
              type="email"
              placeholder="Contact Email"
              value={draft.email}
              onChange={(e) => setDraft({ ...draft, email: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            <input
              type="number"
              min="1"
              placeholder="Lead Time (Days)"
              value={draft.leadTimeDays}
              onChange={(e) => setDraft({ ...draft, leadTimeDays: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
            <input
              type="text"
              placeholder="Payment Terms"
              value={draft.paymentTerms}
              onChange={(e) => setDraft({ ...draft, paymentTerms: e.target.value })}
              className="hud-control rounded-[2px] px-3 py-2 text-xs"
            />
          </div>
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
              className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs text-[#E8F0F5]"
            >
              Add Supplier
            </button>
          </div>
        </form>
      </HudModal>
    </section>
  )
}
