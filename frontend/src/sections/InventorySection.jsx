import React, { useMemo, useState } from 'react'
import { HudSectionHeader } from '../components/HudSectionHeader'
import { HudModal } from '../components/HudModal'
import { StatusBadge } from '../components/StatusBadge'
import { PlusIcon, SearchIcon } from '../components/HudIcons'
import { INVENTORY_CATEGORIES } from '../data/demoData'

export function getStockStatus(item) {
  if (item.quantity <= item.criticalLevel) return { label: 'Critical', variant: 'critical' }
  if (item.quantity <= item.reorderLevel) return { label: 'Low', variant: 'low' }
  return { label: 'Healthy', variant: 'healthy' }
}

const EMPTY_FORM = {
  sku: '',
  name: '',
  category: INVENTORY_CATEGORIES[0],
  quantity: 10,
  reorderLevel: 15,
  criticalLevel: 5,
  unit: 'pcs',
  unitCost: 100,
  location: 'BAY-A1-R01',
}

export function InventorySection({
  inventory,
  movements,
  onAddPart,
  onUpdatePart,
  onDeletePart,
  onRecordMovement,
  isDevData = true,
}) {
  const [search, setSearch] = useState('')
  const [statusFilter, setStatusFilter] = useState('All')
  const [categoryFilter, setCategoryFilter] = useState('All')
  const [sortOrder, setSortOrder] = useState('qty-asc')

  const [formOpen, setFormOpen] = useState(false)
  const [editingItem, setEditingItem] = useState(null)
  const [formState, setFormState] = useState(EMPTY_FORM)
  const [formError, setFormError] = useState('')

  const [adjustItem, setAdjustItem] = useState(null)
  const [adjustDelta, setAdjustDelta] = useState(5)
  const [adjustType, setAdjustType] = useState('RESTOCK')
  const [adjustRef, setAdjustRef] = useState('MANUAL-BAY-ADJ')

  const filteredItems = useMemo(() => {
    const q = search.trim().toLowerCase()
    const rows = inventory.filter((item) => {
      const status = getStockStatus(item).label
      if (statusFilter !== 'All' && status !== statusFilter) return false
      if (categoryFilter !== 'All' && item.category !== categoryFilter) return false
      if (
        q &&
        !item.sku.toLowerCase().includes(q) &&
        !item.name.toLowerCase().includes(q) &&
        !item.location.toLowerCase().includes(q)
      ) {
        return false
      }
      return true
    })

    rows.sort((a, b) => {
      if (sortOrder === 'qty-asc') return a.quantity - b.quantity
      if (sortOrder === 'qty-desc') return b.quantity - a.quantity
      return a.name.localeCompare(b.name)
    })

    return rows
  }, [inventory, search, statusFilter, categoryFilter, sortOrder])

  const openCreateModal = () => {
    setEditingItem(null)
    setFormState(EMPTY_FORM)
    setFormError('')
    setFormOpen(true)
  }

  const openEditModal = (item) => {
    setEditingItem(item)
    setFormState({ ...item })
    setFormError('')
    setFormOpen(true)
  }

  const handleSavePart = (e) => {
    e.preventDefault()
    if (!formState.sku.trim() || !formState.name.trim()) {
      setFormError('SKU and part name are required.')
      return
    }
    if (Number(formState.quantity) < 0 || Number(formState.unitCost) < 0) {
      setFormError('Quantity and unit cost cannot be negative.')
      return
    }
    const normalized = {
      ...formState,
      quantity: Number(formState.quantity),
      reorderLevel: Number(formState.reorderLevel),
      criticalLevel: Number(formState.criticalLevel),
      unitCost: Number(formState.unitCost),
    }
    if (editingItem) {
      onUpdatePart(editingItem.id, normalized)
    } else {
      onAddPart(normalized)
    }
    setFormOpen(false)
  }

  const handleApplyAdjustment = (e) => {
    e.preventDefault()
    if (!adjustItem) return
    const signedDelta =
      adjustType === 'CONSUMPTION' ? -Math.abs(Number(adjustDelta)) : Number(adjustDelta)
    if (adjustItem.quantity + signedDelta < 0) return
    onRecordMovement(adjustItem, adjustType, signedDelta, adjustRef)
    setAdjustItem(null)
  }

  return (
    <section id="inventory" className="mx-auto max-w-[1440px] scroll-mt-16 px-4 py-14 sm:px-6">
      <HudSectionHeader
        code="DEPT // 01"
        title="Inventory & Stock Control"
        subtitle="Filter by health threshold, sort quantities, adjust warehouse bins, and audit every material movement."
        isDevData={isDevData}
        action={
          <button
            type="button"
            onClick={openCreateModal}
            className="inline-flex items-center gap-2 rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs uppercase tracking-wider text-[#E8F0F5] transition hover:bg-[#3A434D]"
          >
            <PlusIcon className="h-3.5 w-3.5" />
            Add Part SKU
          </button>
        }
      />

      {/* Controls Bar */}
      <div className="hud-panel mb-5 grid gap-3 rounded-[3px] p-4 md:grid-cols-12">
        <div className="relative md:col-span-4">
          <SearchIcon className="pointer-events-none absolute left-3 top-2.5 h-4 w-4 text-[#8C939C]" />
          <input
            type="text"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Search SKU, part name, or bay..."
            aria-label="Search inventory"
            className="hud-control w-full rounded-[2px] py-2 pl-9 pr-3 text-xs placeholder:text-[#8C939C] focus:border-[#BFD5E8] focus:outline-none"
          />
        </div>

        <div className="flex flex-wrap items-center gap-1.5 md:col-span-4">
          {['All', 'Healthy', 'Low', 'Critical'].map((level) => (
            <button
              key={level}
              type="button"
              onClick={() => setStatusFilter(level)}
              className={`rounded-[2px] border px-3 py-1.5 font-mono text-[11px] uppercase tracking-wider transition ${
                statusFilter === level
                  ? 'border-[#BFD5E8] bg-[#2C3239] text-[#BFD5E8]'
                  : 'border-[#3A434D] bg-[#15181A] text-[#8C939C] hover:text-[#E8F0F5]'
              }`}
            >
              {level}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-2 gap-2.5 md:col-span-4">
          <select
            value={categoryFilter}
            onChange={(e) => setCategoryFilter(e.target.value)}
            aria-label="Filter by category"
            className="hud-control rounded-[2px] px-2.5 py-2 font-mono text-xs focus:border-[#BFD5E8] focus:outline-none"
          >
            <option value="All">All Categories</option>
            {INVENTORY_CATEGORIES.map((cat) => (
              <option key={cat} value={cat}>
                {cat}
              </option>
            ))}
          </select>

          <select
            value={sortOrder}
            onChange={(e) => setSortOrder(e.target.value)}
            aria-label="Sort inventory"
            className="hud-control rounded-[2px] px-2.5 py-2 font-mono text-xs focus:border-[#BFD5E8] focus:outline-none"
          >
            <option value="qty-asc">Qty: Low to High</option>
            <option value="qty-desc">Qty: High to Low</option>
            <option value="name">Name: A to Z</option>
          </select>
        </div>
      </div>

      {/* Main Inventory Table */}
      <div className="hud-panel overflow-x-auto rounded-[3px]">
        <table className="w-full min-w-[820px] border-collapse text-left text-sm">
          <thead>
            <tr className="border-b border-[#3A434D] bg-[#15181A] font-mono text-[11px] uppercase tracking-wider text-[#8C939C]">
              <th className="px-4 py-3">SKU</th>
              <th className="px-4 py-3">Component</th>
              <th className="px-4 py-3">Category</th>
              <th className="px-4 py-3">On Hand / Min</th>
              <th className="px-4 py-3">Unit Cost</th>
              <th className="px-4 py-3">Bay</th>
              <th className="px-4 py-3">State</th>
              <th className="px-4 py-3 text-right">Actions</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-[#3A434D]/60">
            {filteredItems.map((item) => {
              const badge = getStockStatus(item)
              return (
                <tr key={item.id} className="transition hover:bg-[#1D2126]/70">
                  <td className="px-4 py-3 font-mono text-xs text-[#BFD5E8]">{item.sku}</td>
                  <td className="px-4 py-3 font-medium text-[#E8F0F5]">{item.name}</td>
                  <td className="px-4 py-3 text-xs text-[#8C939C]">{item.category}</td>
                  <td className="px-4 py-3 font-mono text-xs text-[#E8F0F5]">
                    {item.quantity} {item.unit}{' '}
                    <span className="text-[#8C939C]">/ min {item.reorderLevel}</span>
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-[#E8F0F5]">
                    ${Number(item.unitCost).toFixed(2)}
                  </td>
                  <td className="px-4 py-3 font-mono text-xs text-[#8C939C]">{item.location}</td>
                  <td className="px-4 py-3">
                    <StatusBadge label={badge.label} variant={badge.variant} />
                  </td>
                  <td className="px-4 py-3 text-right">
                    <div className="inline-flex items-center gap-1.5">
                      <button
                        type="button"
                        onClick={() => {
                          setAdjustItem(item)
                          setAdjustDelta(5)
                          setAdjustType('RESTOCK')
                        }}
                        className="rounded-[2px] border border-[#4F5964] bg-[#2C3239] px-2.5 py-1 font-mono text-[11px] text-[#BFD5E8] hover:border-[#BFD5E8]"
                      >
                        Adjust
                      </button>
                      <button
                        type="button"
                        onClick={() => openEditModal(item)}
                        className="rounded-[2px] border border-[#3A434D] bg-[#15181A] px-2.5 py-1 font-mono text-[11px] text-[#E8F0F5] hover:border-[#627383]"
                      >
                        Edit
                      </button>
                      <button
                        type="button"
                        onClick={() => onDeletePart(item.id)}
                        className="rounded-[2px] border border-[#B85C5C]/40 bg-[#B85C5C]/10 px-2.5 py-1 font-mono text-[11px] text-[#E59898] hover:border-[#B85C5C]"
                      >
                        Delete
                      </button>
                    </div>
                  </td>
                </tr>
              )
            })}
            {filteredItems.length === 0 && (
              <tr>
                <td colSpan={8} className="px-4 py-10 text-center font-mono text-xs text-[#8C939C]">
                  No inventory components match the current search or filter criteria.
                </td>
              </tr>
            )}
          </tbody>
        </table>
      </div>

      {/* Stock Movement Audit History */}
      <div className="hud-panel mt-6 rounded-[3px] p-5">
        <div className="mb-3 flex items-center justify-between">
          <h3 className="font-mono text-xs uppercase tracking-[0.18em] text-[#BFD5E8]">
            Stock Movement Ledger (Latest Events)
          </h3>
          <span className="font-mono text-[11px] text-[#8C939C]">
            {movements.length} recorded transactions
          </span>
        </div>
        <div className="overflow-x-auto">
          <table className="w-full min-w-[680px] border-collapse text-left text-xs">
            <thead>
              <tr className="border-b border-[#3A434D] font-mono text-[10px] uppercase tracking-wider text-[#8C939C]">
                <th className="py-2 pr-3">Timestamp</th>
                <th className="py-2 pr-3">SKU</th>
                <th className="py-2 pr-3">Part</th>
                <th className="py-2 pr-3">Type</th>
                <th className="py-2 pr-3">Delta</th>
                <th className="py-2 pr-3">Balance</th>
                <th className="py-2">Reference / Actor</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-[#3A434D]/50 font-mono">
              {movements.slice(0, 6).map((mov) => (
                <tr key={mov.id}>
                  <td className="py-2.5 pr-3 text-[#8C939C]">{mov.timestamp}</td>
                  <td className="py-2.5 pr-3 text-[#BFD5E8]">{mov.sku}</td>
                  <td className="py-2.5 pr-3 font-sans text-[#E8F0F5]">{mov.partName}</td>
                  <td className="py-2.5 pr-3">
                    <StatusBadge
                      label={mov.type}
                      variant={mov.delta >= 0 ? 'healthy' : 'low'}
                    />
                  </td>
                  <td
                    className={`py-2.5 pr-3 ${
                      mov.delta >= 0 ? 'text-[#8FD4B0]' : 'text-[#E59898]'
                    }`}
                  >
                    {mov.delta >= 0 ? `+${mov.delta}` : mov.delta}
                  </td>
                  <td className="py-2.5 pr-3 text-[#E8F0F5]">{mov.balanceAfter}</td>
                  <td className="py-2.5 text-[#8C939C]">
                    {mov.reference} · {mov.actor}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Add / Edit Modal */}
      <HudModal
        isOpen={formOpen}
        onClose={() => setFormOpen(false)}
        title={editingItem ? `Edit SKU // ${editingItem.sku}` : 'Register New Inventory Part'}
        subtitle="Changes update local workspace state (PostgreSQL sync connected in Phase 10)"
      >
        <form onSubmit={handleSavePart} className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
                SKU Code
              </label>
              <input
                type="text"
                value={formState.sku}
                onChange={(e) => setFormState({ ...formState, sku: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
                Warehouse Bay
              </label>
              <input
                type="text"
                value={formState.location}
                onChange={(e) => setFormState({ ...formState, location: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
              Part Description
            </label>
            <input
              type="text"
              value={formState.name}
              onChange={(e) => setFormState({ ...formState, name: e.target.value })}
              className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
                Category
              </label>
              <select
                value={formState.category}
                onChange={(e) => setFormState({ ...formState, category: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              >
                {INVENTORY_CATEGORIES.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
                Unit Cost (USD)
              </label>
              <input
                type="number"
                step="0.01"
                value={formState.unitCost}
                onChange={(e) => setFormState({ ...formState, unitCost: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
          </div>

          <div className="grid gap-3 sm:grid-cols-3">
            <div>
              <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
                Quantity
              </label>
              <input
                type="number"
                value={formState.quantity}
                onChange={(e) => setFormState({ ...formState, quantity: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
                Low Threshold
              </label>
              <input
                type="number"
                value={formState.reorderLevel}
                onChange={(e) => setFormState({ ...formState, reorderLevel: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
            <div>
              <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
                Critical Threshold
              </label>
              <input
                type="number"
                value={formState.criticalLevel}
                onChange={(e) => setFormState({ ...formState, criticalLevel: e.target.value })}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
          </div>

          {formError && <p className="font-mono text-xs text-[#E59898]">{formError}</p>}

          <div className="flex justify-end gap-2 pt-2">
            <button
              type="button"
              onClick={() => setFormOpen(false)}
              className="rounded-[2px] border border-[#3A434D] bg-[#15181A] px-4 py-2 font-mono text-xs text-[#8C939C]"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs text-[#E8F0F5]"
            >
              {editingItem ? 'Save Changes' : 'Add Component'}
            </button>
          </div>
        </form>
      </HudModal>

      {/* Stock Adjustment Modal */}
      <HudModal
        isOpen={Boolean(adjustItem)}
        onClose={() => setAdjustItem(null)}
        title={`Stock Movement // ${adjustItem?.sku || ''}`}
        subtitle={adjustItem ? `${adjustItem.name} (Current: ${adjustItem.quantity} ${adjustItem.unit})` : ''}
      >
        <form onSubmit={handleApplyAdjustment} className="space-y-4">
          <div className="grid gap-3 sm:grid-cols-2">
            <div>
              <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
                Movement Type
              </label>
              <select
                value={adjustType}
                onChange={(e) => setAdjustType(e.target.value)}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              >
                <option value="RESTOCK">RESTOCK (+)</option>
                <option value="CONSUMPTION">CONSUMPTION (-)</option>
                <option value="ADJUSTMENT">AUDIT ADJUSTMENT</option>
              </select>
            </div>
            <div>
              <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
                Quantity
              </label>
              <input
                type="number"
                min="1"
                value={adjustDelta}
                onChange={(e) => setAdjustDelta(e.target.value)}
                className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
              />
            </div>
          </div>

          <div>
            <label className="mb-1 block font-mono text-[11px] uppercase text-[#8C939C]">
              Reference Ticket
            </label>
            <input
              type="text"
              value={adjustRef}
              onChange={(e) => setAdjustRef(e.target.value)}
              className="hud-control w-full rounded-[2px] px-3 py-2 text-xs"
            />
          </div>

          <div className="flex justify-end gap-2">
            <button
              type="button"
              onClick={() => setAdjustItem(null)}
              className="rounded-[2px] border border-[#3A434D] bg-[#15181A] px-4 py-2 font-mono text-xs text-[#8C939C]"
            >
              Cancel
            </button>
            <button
              type="submit"
              className="rounded-[2px] border border-[#BFD5E8] bg-[#2C3239] px-4 py-2 font-mono text-xs text-[#E8F0F5]"
            >
              Record Movement
            </button>
          </div>
        </form>
      </HudModal>
    </section>
  )
}
