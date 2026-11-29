const inr = new Intl.NumberFormat('en-IN', { style: 'currency', currency: 'INR', maximumFractionDigits: 2 })

export const formatINR = (value) => inr.format(Number(value || 0))

export const formatDate = (value) =>
  new Date(value).toLocaleString('en-IN', { day: 'numeric', month: 'short', year: 'numeric', hour: '2-digit', minute: '2-digit' })

export const timeAgo = (value) => {
  const diff = (Date.now() - new Date(value).getTime()) / 1000
  if (diff < 60) return 'just now'
  if (diff < 3600) return `${Math.floor(diff / 60)}m ago`
  if (diff < 86400) return `${Math.floor(diff / 3600)}h ago`
  if (diff < 604800) return `${Math.floor(diff / 86400)}d ago`
  return new Date(value).toLocaleDateString('en-IN')
}

export const STATUS_LABELS = {
  placed: 'Placed',
  processing: 'Processing',
  shipped: 'Shipped',
  delivered: 'Delivered',
  completed: 'Completed',
  cancelled: 'Cancelled',
  returned: 'Returned',
}

export const RETURN_REASONS = {
  damaged: 'Item arrived damaged',
  wrong_item: 'Received the wrong item',
  not_as_described: 'Not as described',
  quality: 'Quality not as expected',
  no_longer_needed: 'No longer needed',
  other: 'Other',
}

export const RETURN_STATUS_LABELS = {
  requested: 'Return requested',
  approved: 'Return approved',
  rejected: 'Return rejected',
}

export const formatDay = (value) => new Date(value).toLocaleDateString('en-IN', { day: 'numeric', month: 'short', year: 'numeric' })

export const formatAddress = (a) => `${a.address_line}, ${a.city}, ${a.state} - ${a.pincode}`

export const INDIAN_STATES = [
  'Andhra Pradesh', 'Arunachal Pradesh', 'Assam', 'Bihar', 'Chhattisgarh', 'Goa', 'Gujarat', 'Haryana', 'Himachal Pradesh',
  'Jharkhand', 'Karnataka', 'Kerala', 'Madhya Pradesh', 'Maharashtra', 'Manipur', 'Meghalaya', 'Mizoram', 'Nagaland',
  'Odisha', 'Punjab', 'Rajasthan', 'Sikkim', 'Tamil Nadu', 'Telangana', 'Tripura', 'Uttar Pradesh', 'Uttarakhand',
  'West Bengal', 'Andaman and Nicobar Islands', 'Chandigarh', 'Dadra and Nagar Haveli and Daman and Diu', 'Delhi',
  'Jammu and Kashmir', 'Ladakh', 'Lakshadweep', 'Puducherry',
]

export const PAYMENT_LABELS = {
  wallet: 'ShopKart Wallet',
  upi: 'UPI',
  card: 'Card',
  netbanking: 'Net Banking',
  cod: 'Cash on Delivery',
}

/** Where a refund for this order goes, for user-facing text. */
export const refundDestination = (order) =>
  order.payment_method === 'wallet' ? 'your ShopKart wallet' : order.payment_summary || PAYMENT_LABELS[order.payment_method]

export const homePath = (role) => (role === 'admin' ? '/admin' : role === 'seller' ? '/seller' : '/')

// Where to go after login: the originally requested page, but only if it belongs to this role's area.
export function postLoginPath(role, from) {
  const ok = typeof from === 'string' && from.startsWith('/') && !from.startsWith('//') && !from.endsWith('/login') && from.startsWith('/admin') === (role === 'admin')
  return ok ? from : homePath(role)
}
