import React, { useCallback, useEffect, useState } from 'react'
import { ControlRoomLayout } from './layouts/ControlRoomLayout'
import { useHealthCheck } from './hooks/useHealthCheck'
import {
  analyticsApi,
  authApi,
  employeesApi,
  getStoredToken,
  inventoryApi,
  knowledgeApi,
  onUnauthorized,
  ordersApi,
  setStoredToken,
  suppliersApi,
} from './services/api'
import { AuthModal } from './components/AuthModal'
import { ToastBanner } from './components/ToastBanner'
import { DashboardSection } from './sections/DashboardSection'
import { InventorySection } from './sections/InventorySection'
import { SuppliersSection } from './sections/SuppliersSection'
import { OrdersSection } from './sections/OrdersSection'
import { AiKnowledgeSection } from './sections/AiKnowledgeSection'
import { EmployeesSection } from './sections/EmployeesSection'
import { AnalyticsSection } from './sections/AnalyticsSection'

export function App() {
  const { health } = useHealthCheck()

  const [user, setUser] = useState(null)
  const [authModalOpen, setAuthModalOpen] = useState(false)
  const [notice, setNotice] = useState(null)

  const [loadingData, setLoadingData] = useState(false)
  const [errors, setErrors] = useState({})

  const [inventory, setInventory] = useState([])
  const [categories, setCategories] = useState([])
  const [movements, setMovements] = useState([])
  const [suppliers, setSuppliers] = useState([])
  const [orders, setOrders] = useState([])
  const [financials, setFinancials] = useState(null)
  const [documents, setDocuments] = useState([])
  const [employees, setEmployees] = useState([])
  const [departments, setDepartments] = useState([])
  const [analytics, setAnalytics] = useState(null)

  const notify = useCallback((type, message) => {
    setNotice({ type, message })
  }, [])

  useEffect(() => {
    if (!notice) return undefined
    const timer = setTimeout(() => setNotice(null), 5000)
    return () => clearTimeout(timer)
  }, [notice])

  const clearSessionState = useCallback(() => {
    setStoredToken(null)
    setUser(null)
    setInventory([])
    setCategories([])
    setMovements([])
    setSuppliers([])
    setOrders([])
    setFinancials(null)
    setDocuments([])
    setEmployees([])
    setDepartments([])
    setAnalytics(null)
  }, [])

  useEffect(() => {
    onUnauthorized(() => {
      clearSessionState()
      notify('error', 'Session expired or revoked. Please sign in again.')
    })
  }, [clearSessionState, notify])

  const loadAllDepartments = useCallback(async () => {
    setLoadingData(true)
    const nextErrors = {}

    const results = await Promise.allSettled([
      inventoryApi.listCategories(),
      inventoryApi.listItems({ sort: 'qty_asc' }),
      inventoryApi.listMovements(20),
      suppliersApi.list(),
      ordersApi.list(),
      ordersApi.getFinancialSummary(),
      knowledgeApi.listDocuments(),
      employeesApi.listDepartments(),
      employeesApi.listEmployees(),
      analyticsApi.getOverview(),
    ])

    const [catRes, invRes, movRes, supRes, ordRes, finRes, docRes, deptRes, empRes, anaRes] = results

    if (catRes.status === 'fulfilled') setCategories(catRes.value)
    if (invRes.status === 'fulfilled') setInventory(invRes.value)
    else nextErrors.inventory = invRes.reason?.message
    if (movRes.status === 'fulfilled') setMovements(movRes.value)

    if (supRes.status === 'fulfilled') setSuppliers(supRes.value)
    else nextErrors.suppliers = supRes.reason?.message

    if (ordRes.status === 'fulfilled') setOrders(ordRes.value)
    else nextErrors.orders = ordRes.reason?.message
    if (finRes.status === 'fulfilled') setFinancials(finRes.value)

    if (docRes.status === 'fulfilled') setDocuments(docRes.value)
    else nextErrors.knowledge = docRes.reason?.message

    if (deptRes.status === 'fulfilled') setDepartments(deptRes.value)
    if (empRes.status === 'fulfilled') setEmployees(empRes.value)
    else nextErrors.employees = empRes.reason?.message

    if (anaRes.status === 'fulfilled') setAnalytics(anaRes.value)
    else {
      setAnalytics(null)
      nextErrors.analytics = anaRes.reason?.message
    }

    setErrors(nextErrors)
    setLoadingData(false)
  }, [])

  useEffect(() => {
    const token = getStoredToken()
    if (!token) return
    authApi
      .me()
      .then((me) => {
        setUser(me)
        return loadAllDepartments()
      })
      .catch(() => {
        clearSessionState()
      })
  }, [clearSessionState, loadAllDepartments])

  const handleAuthenticated = async (loggedInUser) => {
    setUser(loggedInUser)
    notify('success', `Signed in as ${loggedInUser.full_name} (${loggedInUser.role}).`)
    await loadAllDepartments()
  }

  const handleLogout = async () => {
    try {
      await authApi.logout()
    } catch {
      // Token may already be expired; still clear local session cleanly
    }
    clearSessionState()
    notify('success', 'Signed out and revoked JWT session.')
  }

  const handleJumpTo = (sectionId) => {
    document.getElementById(sectionId)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  return (
    <ControlRoomLayout
      health={health}
      user={user}
      onOpenAuth={() => setAuthModalOpen(true)}
      onLogout={handleLogout}
    >
      <DashboardSection
        user={user}
        loading={loadingData}
        inventory={inventory}
        suppliers={suppliers}
        orders={orders}
        financials={financials}
        health={health}
        onJumpTo={handleJumpTo}
        onOpenAuth={() => setAuthModalOpen(true)}
      />

      <InventorySection
        user={user}
        inventory={inventory}
        categories={categories}
        movements={movements}
        loading={loadingData}
        error={errors.inventory}
        onRefresh={loadAllDepartments}
        onNotify={notify}
        onOpenAuth={() => setAuthModalOpen(true)}
      />

      <SuppliersSection
        user={user}
        suppliers={suppliers}
        inventory={inventory}
        loading={loadingData}
        error={errors.suppliers}
        onRefresh={loadAllDepartments}
        onNotify={notify}
        onOpenAuth={() => setAuthModalOpen(true)}
      />

      <OrdersSection
        user={user}
        orders={orders}
        inventory={inventory}
        financials={financials}
        loading={loadingData}
        error={errors.orders}
        onRefresh={loadAllDepartments}
        onNotify={notify}
        onOpenAuth={() => setAuthModalOpen(true)}
      />

      <AiKnowledgeSection
        user={user}
        documents={documents}
        loading={loadingData}
        error={errors.knowledge}
        onRefresh={loadAllDepartments}
        onNotify={notify}
        onOpenAuth={() => setAuthModalOpen(true)}
      />

      <EmployeesSection
        user={user}
        employees={employees}
        departments={departments}
        loading={loadingData}
        error={errors.employees}
        onRefresh={loadAllDepartments}
        onNotify={notify}
        onOpenAuth={() => setAuthModalOpen(true)}
      />

      <AnalyticsSection
        user={user}
        analytics={analytics}
        loading={loadingData}
        error={errors.analytics}
        onOpenAuth={() => setAuthModalOpen(true)}
      />

      <AuthModal
        isOpen={authModalOpen}
        onClose={() => setAuthModalOpen(false)}
        onAuthenticated={handleAuthenticated}
      />

      <ToastBanner notice={notice} onDismiss={() => setNotice(null)} />
    </ControlRoomLayout>
  )
}

export default App
