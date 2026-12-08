const API_BASE = import.meta.env.VITE_API_BASE || '/api'

async function request(path, options = {}) {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: {
      Accept: 'application/json',
      ...(options.body ? { 'Content-Type': 'application/json' } : {}),
      ...options.headers,
    },
    ...options,
  })
  const data = await res.json().catch(() => ({}))
  if (!res.ok) {
    const msg = data.detail || data.message || `Request failed (${res.status})`
    throw new Error(typeof msg === 'string' ? msg : JSON.stringify(msg))
  }
  return data
}

export function fetchCatalogue() {
  return request('/catalogue/')
}

export function fetchSiteContent() {
  return request('/content/')
}

export function fetchProducts(params = {}) {
  const q = new URLSearchParams(params).toString()
  return request(`/products/${q ? `?${q}` : ''}`)
}

export function fetchProduct(slug) {
  return request(`/products/${slug}/`)
}

export function createLead(payload) {
  return request('/leads/', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function createCheckout(payload) {
  return request('/checkout/', {
    method: 'POST',
    body: JSON.stringify(payload),
  })
}

export function fetchOrder(orderId) {
  return request(`/orders/${orderId}/`)
}

export function imageUrl(path) {
  if (!path) return '/logo.jpg'
  if (path.startsWith('http') || path.startsWith('/')) return path
  return `/${path}`
}

export function formatMoney(amount, currency = 'AUD') {
  if (amount == null || amount === '') return 'Request Price'
  const n = Number(amount)
  return `${currency} $${n.toLocaleString('en-AU', { maximumFractionDigits: 2 })}`
}
