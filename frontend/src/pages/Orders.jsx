import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import Loader, { EmptyState, StatusBadge } from '../components/Loader'
import ProductImage from '../components/ProductImage'
import { formatDate, formatINR, PAYMENT_LABELS } from '../utils/format'

export default function Orders() {
  const [orders, setOrders] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.orders().then(setOrders).catch((e) => setError(e.message))
  }, [])

  if (error) return <div className="alert alert-error">{error}</div>
  if (!orders) return <Loader />
  if (orders.length === 0) {
    return (
      <EmptyState title="No orders yet">
        <p className="muted">When you place an order it will show up here.</p>
        <Link to="/" className="btn btn-primary">
          Browse products
        </Link>
      </EmptyState>
    )
  }

  return (
    <div>
      <h1>My Orders</h1>
      <div className="stack">
        {orders.map((o) => (
          <Link key={o.id} to={`/orders/${o.id}`} className="card order-card">
            <div className="order-card-head">
              <div>
                <strong>Order #{o.id}</strong>
                <div className="muted small">{formatDate(o.created_at)}</div>
              </div>
              <StatusBadge status={o.status} />
            </div>
            <div className="order-thumbs">
              {o.items.slice(0, 4).map((i) => (
                <ProductImage key={i.id} src={i.product_image_url} name={i.product_name} className="thumb" />
              ))}
              {o.items.length > 4 && <span className="muted">+{o.items.length - 4} more</span>}
            </div>
            <div className="order-card-foot">
              <span className="muted">
                {o.items.length} item{o.items.length > 1 ? 's' : ''} · {PAYMENT_LABELS[o.payment_method] || 'Wallet'}
              </span>
              <strong>{formatINR(o.total_amount)}</strong>
            </div>
          </Link>
        ))}
      </div>
    </div>
  )
}
