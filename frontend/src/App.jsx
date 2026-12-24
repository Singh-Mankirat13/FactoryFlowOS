import React, { useState } from 'react'
import { ControlRoomLayout } from './layouts/ControlRoomLayout'
import { useHealthCheck } from './hooks/useHealthCheck'
import {
  FINANCIAL_SUMMARY_DEV,
  INITIAL_CHAT_HISTORY,
  INITIAL_DOCUMENTS,
  INITIAL_EMPLOYEES,
  INITIAL_INVENTORY,
  INITIAL_ORDERS,
  INITIAL_STOCK_MOVEMENTS,
  INITIAL_SUPPLIERS,
} from './data/demoData'
import { DashboardSection } from './sections/DashboardSection'
import { InventorySection } from './sections/InventorySection'
import { SuppliersSection } from './sections/SuppliersSection'
import { OrdersSection } from './sections/OrdersSection'
import { AiKnowledgeSection } from './sections/AiKnowledgeSection'
import { EmployeesSection } from './sections/EmployeesSection'
import { AnalyticsSection } from './sections/AnalyticsSection'

export function App() {
  const { health } = useHealthCheck()

  const [inventory, setInventory] = useState(INITIAL_INVENTORY)
  const [movements, setMovements] = useState(INITIAL_STOCK_MOVEMENTS)
  const [suppliers, setSuppliers] = useState(INITIAL_SUPPLIERS)
  const [orders, setOrders] = useState(INITIAL_ORDERS)
  const [financials, setFinancials] = useState(FINANCIAL_SUMMARY_DEV)
  const [documents, setDocuments] = useState(INITIAL_DOCUMENTS)
  const [chatHistory, setChatHistory] = useState(INITIAL_CHAT_HISTORY)
  const [employees, setEmployees] = useState(INITIAL_EMPLOYEES)

  const handleJumpTo = (sectionId) => {
    document.getElementById(sectionId)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  const handleAddPart = (part) => {
    const newId = `inv-${Date.now()}`
    setInventory((prev) => [{ ...part, id: newId }, ...prev])
    setMovements((prev) => [
      {
        id: `mov-${Date.now()}`,
        sku: part.sku,
        partName: part.name,
        type: 'INITIAL',
        delta: part.quantity,
        balanceAfter: part.quantity,
        reference: 'NEW-SKU-REG',
        actor: 'Dev Preview',
        timestamp: 'Just now',
      },
      ...prev,
    ])
  }

  const handleUpdatePart = (id, updated) => {
    setInventory((prev) => prev.map((item) => (item.id === id ? { ...item, ...updated } : item)))
  }

  const handleDeletePart = (id) => {
    setInventory((prev) => prev.filter((item) => item.id !== id))
  }

  const handleRecordMovement = (item, type, delta, reference) => {
    const nextBalance = Math.max(0, item.quantity + delta)
    setInventory((prev) =>
      prev.map((row) => (row.id === item.id ? { ...row, quantity: nextBalance } : row)),
    )
    setMovements((prev) => [
      {
        id: `mov-${Date.now()}`,
        sku: item.sku,
        partName: item.name,
        type,
        delta,
        balanceAfter: nextBalance,
        reference: reference || 'MANUAL',
        actor: 'Dev Preview',
        timestamp: 'Just now',
      },
      ...prev,
    ])
  }

  const handleAddSupplier = (sup) => {
    setSuppliers((prev) => [{ ...sup, id: `sup-${Date.now()}` }, ...prev])
  }

  const handleCreateOrder = (payload) => {
    const orderNum = `ORD-2026-0${420 + orders.length}`
    const newOrder = {
      id: orderNum,
      customer: payload.customer,
      productSummary: `${payload.qty}x ${payload.productName}`,
      status: 'Pending',
      createdAt: 'Just now',
      updatedAt: 'Just now',
      revenue: payload.revenue,
      materialCost: payload.materialCost,
      laborOverhead: payload.laborOverhead,
      items: [{ product: payload.productName, qty: payload.qty, unitPrice: payload.unitPrice }],
      materialsConsumed: [],
      plannedBom: payload.plannedSku ? [payload.plannedSku] : [],
    }
    setOrders((prev) => [newOrder, ...prev])
  }

  const handleConsumeMaterials = (orderId) => {
    const targetOrder = orders.find((o) => o.id === orderId)
    if (!targetOrder) return { ok: false, message: 'Order not found.' }
    if (targetOrder.status !== 'Pending') {
      return { ok: false, message: 'Materials already consumed for this order.' }
    }

    const bom =
      targetOrder.plannedBom && targetOrder.plannedBom.length > 0
        ? targetOrder.plannedBom
        : [{ id: inventory[0]?.id, sku: inventory[0]?.sku, name: inventory[0]?.name, qty: 2, unitCost: inventory[0]?.unitCost || 0 }]

    for (const req of bom) {
      const inv = inventory.find((i) => i.id === req.id)
      if (!inv || inv.quantity < req.qty) {
        return {
          ok: false,
          message: `Insufficient stock for ${req.sku}. Required ${req.qty}, available ${inv ? inv.quantity : 0}.`,
        }
      }
    }

    const consumedRecords = []
    bom.forEach((req) => {
      const inv = inventory.find((i) => i.id === req.id)
      if (inv) {
        handleRecordMovement(inv, 'CONSUMPTION', -req.qty, orderId)
        consumedRecords.push({ sku: inv.sku, name: inv.name, qty: req.qty, unitCost: inv.unitCost })
      }
    })

    const matCost = consumedRecords.reduce((acc, m) => acc + m.qty * m.unitCost, 0)
    setOrders((prev) =>
      prev.map((o) =>
        o.id === orderId
          ? {
              ...o,
              status: 'In Production',
              updatedAt: 'Just now',
              materialCost: matCost,
              materialsConsumed: consumedRecords,
            }
          : o,
      ),
    )
    setFinancials((prev) => ({
      ...prev,
      monthlyExpenses: prev.monthlyExpenses + matCost,
      cashBalance: prev.cashBalance - matCost,
    }))
    return {
      ok: true,
      message: `${orderId} transitioned to In Production and deducted BOM stock.`,
    }
  }

  const handleUploadDocument = (doc) => {
    setDocuments((prev) => [
      {
        id: `doc-${Date.now()}`,
        filename: doc.filename,
        format: doc.format,
        sizeKb: doc.sizeKb,
        accessScope: doc.accessScope,
        status: 'Indexed',
        chunks: Math.max(4, Math.round(doc.sizeKb / 25)),
        uploadedBy: 'Dev Operator',
        uploadedAt: '2026-12-24',
      },
      ...prev,
    ])
  }

  const handleAskQuestion = (promptText) => {
    const lower = promptText.toLowerCase()
    const matchedDoc =
      documents.find((d) => lower.includes('brake') && d.filename.toLowerCase().includes('brake')) ||
      documents.find((d) => lower.includes('ecu') && d.filename.toLowerCase().includes('ecu')) ||
      documents[0]

    const userMsg = {
      id: `msg-${Date.now()}-u`,
      role: 'user',
      text: promptText,
      timestamp: 'Now',
    }
    const botMsg = {
      id: `msg-${Date.now()}-a`,
      role: 'assistant',
      text: `[Phase 2 Preview Retrieval] Located matching specification entries inside "${matchedDoc?.filename || 'SOP Library'}". Live pgvector embedding search and LLM synthesis will run directly from PostgreSQL in Phase 9/10.`,
      timestamp: 'Now',
      citations: matchedDoc
        ? [
            {
              document: matchedDoc.filename,
              chunk: 'Chunk #04 · Preview Match',
              score: 0.89,
              excerpt: `Indexed under ${matchedDoc.accessScope} visibility (${matchedDoc.chunks} chunks ready).`,
            },
          ]
        : [],
    }
    setChatHistory((prev) => [...prev, userMsg, botMsg])
  }

  const handleMarkAttendance = (empId, status) => {
    setEmployees((prev) =>
      prev.map((e) => (e.id === empId ? { ...e, attendance: status } : e)),
    )
  }

  return (
    <ControlRoomLayout health={health}>
      <DashboardSection
        inventory={inventory}
        suppliers={suppliers}
        orders={orders}
        financials={financials}
        health={health}
        onJumpTo={handleJumpTo}
        isDevData
      />
      <InventorySection
        inventory={inventory}
        movements={movements}
        onAddPart={handleAddPart}
        onUpdatePart={handleUpdatePart}
        onDeletePart={handleDeletePart}
        onRecordMovement={handleRecordMovement}
        isDevData
      />
      <SuppliersSection suppliers={suppliers} onAddSupplier={handleAddSupplier} isDevData />
      <OrdersSection
        orders={orders}
        inventory={inventory}
        financials={financials}
        onCreateOrder={handleCreateOrder}
        onConsumeMaterials={handleConsumeMaterials}
        isDevData
      />
      <AiKnowledgeSection
        documents={documents}
        chatHistory={chatHistory}
        onUploadDocument={handleUploadDocument}
        onAskQuestion={handleAskQuestion}
        isDevData
      />
      <EmployeesSection
        employees={employees}
        onMarkAttendance={handleMarkAttendance}
        isDevData
      />
      <AnalyticsSection suppliers={suppliers} employees={employees} isDevData />
    </ControlRoomLayout>
  )
}

export default App
