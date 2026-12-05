const BASE_URL = (import.meta.env.VITE_API_URL || '').replace(/\/$/, '')
const TOKEN_KEY = 'shopkart_token'

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (t) => localStorage.setItem(TOKEN_KEY, t),
  clear: () => localStorage.removeItem(TOKEN_KEY),
}

export class ApiError extends Error {
  constructor(message, status) {
    super(message)
    this.status = status
  }
}

function parseError(data, status) {
  const detail = data?.detail
  if (typeof detail === 'string') return detail
  if (Array.isArray(detail) && detail.length) {
    return detail
      .map((d) => {
        const msg = d.msg || ''
        // Custom validators already produce user-facing sentences ("Card has expired").
        if (msg.startsWith('Value error, ')) return msg.slice('Value error, '.length)
        const name = Array.isArray(d.loc) ? [...d.loc].reverse().find((l) => typeof l === 'string' && l !== 'body') : ''
        const label = name ? name.charAt(0).toUpperCase() + name.slice(1).replace(/_/g, ' ') : ''
        return label ? `${label}: ${msg}` : msg
      })
      .join('; ')
  }
  if (status >= 502 && status <= 504) return 'The server is temporarily unavailable. Please try again in a moment.'
  return status >= 500 ? 'Something went wrong. Please try again.' : `Request failed (${status})`
}

const RETRYABLE = new Set([502, 503, 504])
const wait = (ms) => new Promise((r) => setTimeout(r, ms))

export async function request(path, { method = 'GET', body, params, form } = {}) {
  let url = `${BASE_URL}/api${path}`
  if (params) {
    const qs = new URLSearchParams()
    Object.entries(params).forEach(([k, v]) => {
      if (v !== undefined && v !== null && v !== '') qs.append(k, v)
    })
    const s = qs.toString()
    if (s) url += `?${s}`
  }
  const headers = {}
  const token = tokenStore.get()
  if (token) headers.Authorization = `Bearer ${token}`
  let payload
  if (form) {
    payload = form
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json'
    payload = JSON.stringify(body)
  }

  // GETs are safe to repeat, so retry once if the server is briefly unavailable (e.g. restarting).
  let res
  for (let attempt = 0; ; attempt++) {
    const canRetry = method === 'GET' && attempt === 0
    try {
      res = await fetch(url, { method, headers, body: payload })
    } catch {
      if (canRetry) {
        await wait(1000)
        continue
      }
      throw new ApiError('Unable to reach the server. Check your connection.', 0)
    }
    if (canRetry && RETRYABLE.has(res.status)) {
      await wait(1000)
      continue
    }
    break
  }

  const text = await res.text()
  let data = null
  if (text) {
    try {
      data = JSON.parse(text)
    } catch {
      data = null
    }
  }
  if (!res.ok) {
    if (res.status === 401 && token) {
      tokenStore.clear()
      window.dispatchEvent(new Event('auth:logout'))
    }
    throw new ApiError(parseError(data, res.status), res.status)
  }
  return data
}

export function assetUrl(path) {
  if (!path) return null
  if (/^https?:\/\//i.test(path)) return path
  return `${BASE_URL}${path}`
}

export const api = {
  // auth
  signup: (body) => request('/auth/signup', { method: 'POST', body }),
  login: (body) => request('/auth/login', { method: 'POST', body }),
  me: () => request('/users/me'),
  updateMe: (body) => request('/users/me', { method: 'PATCH', body }),
  changePassword: (body) => request('/users/me/change-password', { method: 'POST', body }),

  // products
  products: (params) => request('/products', { params }),
  product: (id) => request(`/products/${id}`),
  categories: () => request('/products/categories'),

  // reviews
  reviews: (productId, params) => request(`/products/${productId}/reviews`, { params }),
  myReview: (productId) => request(`/products/${productId}/reviews/me`),
  saveReview: (productId, body) => request(`/products/${productId}/reviews/me`, { method: 'PUT', body }),
  deleteReview: (productId) => request(`/products/${productId}/reviews/me`, { method: 'DELETE' }),

  // wishlist
  wishlist: () => request('/wishlist'),
  wishlistIds: () => request('/wishlist/ids'),
  addToWishlist: (product_id) => request('/wishlist', { method: 'POST', body: { product_id } }),
  removeFromWishlist: (productId) => request(`/wishlist/${productId}`, { method: 'DELETE' }),

  // addresses
  addresses: () => request('/addresses'),
  createAddress: (body) => request('/addresses', { method: 'POST', body }),
  updateAddress: (id, body) => request(`/addresses/${id}`, { method: 'PUT', body }),
  setDefaultAddress: (id) => request(`/addresses/${id}/default`, { method: 'POST' }),
  deleteAddress: (id) => request(`/addresses/${id}`, { method: 'DELETE' }),

  // coupons
  coupons: () => request('/coupons'),
  applyCoupon: (code) => request('/coupons/apply', { method: 'POST', body: { code } }),

  // seller
  sellerProducts: () => request('/seller/products'),
  sellerProduct: (id) => request(`/seller/products/${id}`),
  createProduct: (body) => request('/seller/products', { method: 'POST', body }),
  updateProduct: (id, body) => request(`/seller/products/${id}`, { method: 'PATCH', body }),
  deleteProduct: (id) => request(`/seller/products/${id}`, { method: 'DELETE' }),
  uploadImage: (file) => {
    const form = new FormData()
    form.append('file', file)
    return request('/seller/uploads/image', { method: 'POST', form })
  },
  sellerOrders: (params) => request('/seller/orders', { params }),
  updateItemStatus: (id, status) => request(`/seller/order-items/${id}/status`, { method: 'PATCH', body: { status } }),
  sellerStats: () => request('/seller/stats'),
  sellerAnalytics: (days) => request('/seller/analytics', { params: { days } }),
  sellerReturns: (params) => request('/seller/returns', { params }),
  approveReturn: (id) => request(`/seller/returns/${id}/approve`, { method: 'POST' }),
  rejectReturn: (id, note) => request(`/seller/returns/${id}/reject`, { method: 'POST', body: { note } }),

  // cart
  cart: () => request('/cart'),
  addToCart: (product_id, quantity = 1) => request('/cart/items', { method: 'POST', body: { product_id, quantity } }),
  updateCartItem: (id, quantity) => request(`/cart/items/${id}`, { method: 'PATCH', body: { quantity } }),
  removeCartItem: (id) => request(`/cart/items/${id}`, { method: 'DELETE' }),
  clearCart: () => request('/cart', { method: 'DELETE' }),

  // orders
  checkout: (body) => request('/orders/checkout', { method: 'POST', body }),
  orders: () => request('/orders'),
  order: (id) => request(`/orders/${id}`),
  cancelOrder: (id) => request(`/orders/${id}/cancel`, { method: 'POST' }),
  requestReturn: (orderId, itemId, body) => request(`/orders/${orderId}/items/${itemId}/return`, { method: 'POST', body }),

  // wallet
  wallet: () => request('/wallet'),
  topUp: (amount, payment) => request('/wallet/topup', { method: 'POST', body: { amount, payment } }),

  // admin
  adminStats: () => request('/admin/stats'),
  adminUsers: (params) => request('/admin/users', { params }),
  adminUpdateUser: (id, body) => request(`/admin/users/${id}`, { method: 'PATCH', body }),
  adminAdjustWallet: (id, body) => request(`/admin/users/${id}/wallet`, { method: 'POST', body }),
  adminProducts: (params) => request('/admin/products', { params }),
  adminModerateProduct: (id, body) => request(`/admin/products/${id}`, { method: 'PATCH', body }),
  adminOrders: (params) => request('/admin/orders', { params }),
  adminCancelOrder: (id) => request(`/admin/orders/${id}/cancel`, { method: 'POST' }),
  adminBroadcast: (body) => request('/admin/broadcast', { method: 'POST', body }),
  adminCoupons: () => request('/admin/coupons'),
  adminCreateCoupon: (body) => request('/admin/coupons', { method: 'POST', body }),
  adminUpdateCoupon: (id, body) => request(`/admin/coupons/${id}`, { method: 'PATCH', body }),

  // notifications
  notifications: (params) => request('/notifications', { params }),
  unreadCount: () => request('/notifications/unread-count'),
  markRead: (id) => request(`/notifications/${id}/read`, { method: 'POST' }),
  markAllRead: () => request('/notifications/read-all', { method: 'POST' }),

  // shopping assistant
  chatWelcome: () => request('/chat/welcome'),
  chat: (message, history = []) => request('/chat', { method: 'POST', body: { message, history } }),
}
