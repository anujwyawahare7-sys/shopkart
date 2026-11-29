import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import Loader, { StatusBadge } from '../../components/Loader'
import SellerAnalytics from '../../components/SellerAnalytics'
import { useAuth } from '../../context/AuthContext'
import { formatDate, formatINR } from '../../utils/format'

export default function SellerDashboard() {
  const { user } = useAuth()
  const [stats, setStats] = useState(null)
  const [recent, setRecent] = useState([])
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([api.sellerStats(), api.sellerOrders({ limit: 5 })])
      .then(([s, r]) => {
        setStats(s)
        setRecent(r)
      })
      .catch((e) => setError(e.message))
  }, [])

  if (error) return <div className="alert alert-error">{error}</div>
  if (!stats) return <Loader />

  const cards = [
    { label: 'Wallet balance', value: formatINR(stats.wallet_balance), link: '/wallet' },
    { label: 'Gross sales', value: formatINR(stats.total_revenue) },
    { label: 'Units sold', value: stats.total_units_sold },
    { label: 'Pending fulfilment', value: stats.pending_items, link: '/seller/orders' },
    { label: 'Return requests', value: stats.pending_returns, link: '/seller/returns', warn: stats.pending_returns > 0 },
    { label: 'Active products', value: `${stats.active_products} / ${stats.total_products}`, link: '/seller/products' },
    { label: 'Low stock (≤5)', value: stats.low_stock_products, link: '/seller/products', warn: stats.low_stock_products > 0 },
  ]

  return (
    <div>
      <div className="page-head">
        <div>
          <h1>Hello, {user.full_name.split(' ')[0]}</h1>
          <div className="muted">{user.store_name} · Seller dashboard</div>
        </div>
        <Link to="/seller/products/new" className="btn btn-primary">
          + Add product
        </Link>
      </div>

      <div className="stats-grid">
        {cards.map((c) => {
          const inner = (
            <>
              <span className="muted small">{c.label}</span>
              <strong className={c.warn ? 'text-warning' : ''}>{c.value}</strong>
            </>
          )
          return c.link ? (
            <Link key={c.label} to={c.link} className="card stat">
              {inner}
            </Link>
          ) : (
            <div key={c.label} className="card stat">
              {inner}
            </div>
          )
        })}
      </div>

      <SellerAnalytics />

      <div className="card">
        <div className="page-head">
          <h3>Recent orders</h3>
          <Link to="/seller/orders">View all</Link>
        </div>
        {recent.length === 0 ? (
          <p className="muted">No orders yet. Share your products to get your first sale!</p>
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Order</th>
                  <th>Product</th>
                  <th>Buyer</th>
                  <th className="right">Amount</th>
                  <th>Status</th>
                </tr>
              </thead>
              <tbody>
                {recent.map((i) => (
                  <tr key={i.id}>
                    <td>
                      #{i.order_id}
                      <div className="muted small">{formatDate(i.ordered_at)}</div>
                    </td>
                    <td>
                      {i.product_name} × {i.quantity}
                    </td>
                    <td>{i.buyer_name}</td>
                    <td className="right">{formatINR(i.subtotal)}</td>
                    <td>
                      <StatusBadge status={i.status} />
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
