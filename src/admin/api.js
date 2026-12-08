const API_BASE = import.meta.env.VITE_API_BASE || '/api'
const TOKEN_KEY = 'mc_admin_token'

export function getToken() {
  try { return localStorage.getItem(TOKEN_KEY) || '' } catch { return '' }
}

export function setToken(token) {
  try {
    if (token) localStorage.setItem(TOKEN_KEY, token)
    else localStorage.removeItem(TOKEN_KEY)
  } catch { /* ignore */ }
}

async function adminRequest(path, options = {}) {
  const headers = {
    Accept: 'application/json',
    ...(options.body && !(options.body instanceof FormData)
      ? { 'Content-Type': 'application/json' }
      : {}),
    ...options.headers,
  }
  const token = getToken()
  if (token) headers.Authorization = `Token ${token}`

  const res = await fetch(`${API_BASE}${path}`, { ...options, headers })
  if (res.status === 204) return null
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const msg = data.detail || data.message || JSON.stringify(data) || `Error ${res.status}`
    throw new Error(typeof msg === 'string' ? msg : 'Request failed')
  }
  return data
}

export const adminApi = {
  login: (username, password) =>
    adminRequest('/auth/login/', {
      method: 'POST',
      body: JSON.stringify({ username, password }),
    }),
  logout: () => adminRequest('/auth/logout/', { method: 'POST' }),
  me: () => adminRequest('/auth/me/'),
  dashboard: () => adminRequest('/manage/dashboard/'),
  products: (params = {}) => {
    const q = new URLSearchParams(params).toString()
    return adminRequest(`/manage/products/${q ? `?${q}` : ''}`)
  },
  product: (slug) => adminRequest(`/manage/products/${slug}/`),
  createProduct: (payload) =>
    adminRequest('/manage/products/', { method: 'POST', body: JSON.stringify(payload) }),
  updateProduct: (slug, payload) =>
    adminRequest(`/manage/products/${slug}/`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  deleteProduct: (slug) =>
    adminRequest(`/manage/products/${slug}/`, { method: 'DELETE' }),
  uploadProductImage: (slug, file) => {
    const body = new FormData()
    body.append('image', file)
    return adminRequest(`/manage/products/${slug}/upload/`, { method: 'POST', body })
  },
  categories: () => adminRequest('/manage/categories/'),
  settings: () => adminRequest('/manage/settings/'),
  updateSettings: (payload) =>
    adminRequest('/manage/settings/', { method: 'PATCH', body: JSON.stringify(payload) }),
  content: () => adminRequest('/manage/content/'),
  updateContent: (pages) =>
    adminRequest('/manage/content/', { method: 'PUT', body: JSON.stringify({ pages }) }),
  bulkSale: (payload) =>
    adminRequest('/manage/sale/', { method: 'POST', body: JSON.stringify(payload) }),
  leads: (params = {}) => {
    const q = new URLSearchParams(params).toString()
    return adminRequest(`/manage/leads/${q ? `?${q}` : ''}`)
  },
  updateLead: (id, payload) =>
    adminRequest(`/manage/leads/${id}/`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
  deleteLead: (id) =>
    adminRequest(`/manage/leads/${id}/`, { method: 'DELETE' }),
  orders: (params = {}) => {
    const q = new URLSearchParams(params).toString()
    return adminRequest(`/manage/orders/${q ? `?${q}` : ''}`)
  },
  order: (id) => adminRequest(`/manage/orders/${id}/`),
  refundOrder: (id, payload) =>
    adminRequest(`/manage/orders/${id}/refund/`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
}
