import React, { useCallback, useEffect, useState } from 'react'
import { ControlRoomLayout } from './layouts/ControlRoomLayout'
import {
  analyticsApi,
  authApi,
  getStoredToken,
  inventoryApi,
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
import { AnalyticsSection } from './sections/AnalyticsSection'

export function App() {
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
    setAnalytics(null)
  }, [])

  useEffect(() => {
    onUnauthorized(() => {
      clearSessionState()
      notify('error', 'Session expired. Please sign in again.')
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
      analyticsApi.getOverview(),
    ])

    const [catRes, invRes, movRes, supRes, ordRes, anaRes] = results

    if (catRes.status === 'fulfilled') setCategories(catRes.value)
    if (invRes.status === 'fulfilled') setInventory(invRes.value)
    else nextErrors.inventory = invRes.reason?.message
    if (movRes.status === 'fulfilled') setMovements(movRes.value)

    if (supRes.status === 'fulfilled') setSuppliers(supRes.value)
    else nextErrors.suppliers = supRes.reason?.message

    if (ordRes.status === 'fulfilled') setOrders(ordRes.value)
    else nextErrors.orders = ordRes.reason?.message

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
      // Session cleanup still proceeds
    }
    clearSessionState()
    notify('success', 'Signed out.')
  }

  const handleJumpTo = (sectionId) => {
    document.getElementById(sectionId)?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }

  return (
    <ControlRoomLayout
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
        loading={loadingData}
        error={errors.orders}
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
