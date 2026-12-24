const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1'
const TOKEN_KEY = 'factoryflow_token'

export class ApiError extends Error {
  constructor(message, status, detail = null) {
    super(message)
    this.name = 'ApiError'
    this.status = status
    this.detail = detail
  }
}

export function getStoredToken() {
  return localStorage.getItem(TOKEN_KEY)
}

export function setStoredToken(token) {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token)
  } else {
    localStorage.removeItem(TOKEN_KEY)
  }
}

let unauthorizedListener = null
export function onUnauthorized(listener) {
  unauthorizedListener = listener
}

function formatErrorDetail(payload, status) {
  if (!payload || typeof payload !== 'object') {
    return typeof payload === 'string' && payload ? payload : `Request failed (${status})`
  }
  if (typeof payload.detail === 'string') return payload.detail
  if (Array.isArray(payload.detail)) {
    return payload.detail.map((e) => e.msg || JSON.stringify(e)).join('; ')
  }
  return payload.message || `Request failed (${status})`
}

export async function apiRequest(path, options = {}) {
  const token = getStoredToken()
  const isFormData = options.body instanceof FormData
  const headers = {
    ...(isFormData ? {} : { 'Content-Type': 'application/json' }),
    ...(token ? { Authorization: `Bearer ${token}` } : {}),
    ...(options.headers || {}),
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  })

  const contentType = response.headers.get('content-type') || ''
  const payload = contentType.includes('application/json')
    ? await response.json()
    : await response.text()

  if (!response.ok) {
    if (response.status === 401 && !options.skipAuthReset && unauthorizedListener) {
      unauthorizedListener()
    }
    throw new ApiError(formatErrorDetail(payload, response.status), response.status, payload)
  }

  return payload
}

export const systemApi = {
  getHealth: () => apiRequest('/health', { skipAuthReset: true }),
}

export const authApi = {
  register: (body) =>
    apiRequest('/auth/register', { method: 'POST', body: JSON.stringify(body), skipAuthReset: true }),
  login: (body) =>
    apiRequest('/auth/login', { method: 'POST', body: JSON.stringify(body), skipAuthReset: true }),
  logout: () => apiRequest('/auth/logout', { method: 'POST' }),
  me: () => apiRequest('/auth/me'),
}

export const inventoryApi = {
  listCategories: () => apiRequest('/inventory/categories'),
  listItems: (params = {}) => {
    const qs = new URLSearchParams()
    if (params.search) qs.set('search', params.search)
    if (params.status && params.status !== 'all') qs.set('status', params.status)
    if (params.category_id && params.category_id !== 'all') qs.set('category_id', params.category_id)
    if (params.sort) qs.set('sort', params.sort)
    const suffix = qs.toString() ? `?${qs.toString()}` : ''
    return apiRequest(`/inventory${suffix}`)
  },
  listMovements: (limit = 20) => apiRequest(`/inventory/movements?limit=${limit}`),
  createItem: (body) => apiRequest('/inventory', { method: 'POST', body: JSON.stringify(body) }),
  updateItem: (id, body) => apiRequest(`/inventory/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),
  deleteItem: (id) => apiRequest(`/inventory/${id}`, { method: 'DELETE' }),
  recordMovement: (id, body) =>
    apiRequest(`/inventory/${id}/movements`, { method: 'POST', body: JSON.stringify(body) }),
}

export const suppliersApi = {
  list: (search = '') => {
    const qs = search ? `?search=${encodeURIComponent(search)}` : ''
    return apiRequest(`/suppliers${qs}`)
  },
  compare: (supplierIds = []) => {
    const qs = new URLSearchParams()
    supplierIds.forEach((id) => qs.append('supplier_ids', id))
    const suffix = qs.toString() ? `?${qs.toString()}` : ''
    return apiRequest(`/suppliers/compare${suffix}`)
  },
  create: (body) => apiRequest('/suppliers', { method: 'POST', body: JSON.stringify(body) }),
  addProduct: (supplierId, body) =>
    apiRequest(`/suppliers/${supplierId}/products`, { method: 'POST', body: JSON.stringify(body) }),
  updateProduct: (supplierId, productId, body) =>
    apiRequest(`/suppliers/${supplierId}/products/${productId}`, {
      method: 'PATCH',
      body: JSON.stringify(body),
    }),
}

export const ordersApi = {
  list: (statusFilter = '') => {
    const qs = statusFilter && statusFilter !== 'All' ? `?status=${encodeURIComponent(statusFilter)}` : ''
    return apiRequest(`/orders${qs}`)
  },
  getFinancialSummary: () => apiRequest('/orders/financials/summary'),
  create: (body) => apiRequest('/orders', { method: 'POST', body: JSON.stringify(body) }),
  consume: (orderId, materials) =>
    apiRequest(`/orders/${orderId}/consume`, {
      method: 'POST',
      body: JSON.stringify({ materials }),
    }),
  updateStatus: (orderId, status) =>
    apiRequest(`/orders/${orderId}/status`, {
      method: 'PATCH',
      body: JSON.stringify({ status }),
    }),
}

export const knowledgeApi = {
  listDocuments: () => apiRequest('/knowledge/documents'),
  uploadDocument: (file, accessScope) => {
    const formData = new FormData()
    formData.append('file', file)
    formData.append('access_scope', accessScope)
    return apiRequest('/knowledge/documents', { method: 'POST', body: formData })
  },
  deleteDocument: (docId) => apiRequest(`/knowledge/documents/${docId}`, { method: 'DELETE' }),
  query: (question, topK = 4) =>
    apiRequest('/knowledge/query', {
      method: 'POST',
      body: JSON.stringify({ question, top_k: topK }),
    }),
}

export const employeesApi = {
  listDepartments: () => apiRequest('/employees/departments'),
  listEmployees: (params = {}) => {
    const qs = new URLSearchParams()
    if (params.department_id && params.department_id !== 'All') qs.set('department_id', params.department_id)
    if (params.search) qs.set('search', params.search)
    const suffix = qs.toString() ? `?${qs.toString()}` : ''
    return apiRequest(`/employees${suffix}`)
  },
  createEmployee: (body) => apiRequest('/employees', { method: 'POST', body: JSON.stringify(body) }),
  recordAttendance: (employeeId, body) =>
    apiRequest(`/employees/${employeeId}/attendance`, { method: 'POST', body: JSON.stringify(body) }),
  recordPerformance: (employeeId, body) =>
    apiRequest(`/employees/${employeeId}/performance`, { method: 'POST', body: JSON.stringify(body) }),
}

export const analyticsApi = {
  getOverview: () => apiRequest('/analytics/overview'),
}
