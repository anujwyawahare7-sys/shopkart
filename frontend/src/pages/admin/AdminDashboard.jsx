import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import Loader, { PaymentStatusBadge, StatusBadge } from '../../components/Loader'
import { useToast } from '../../context/ToastContext'
import { formatDate, formatINR, PAYMENT_LABELS } from '../../utils/format'

export default function AdminDashboard() {
  const toast = useToast()
  const [stats, setStats] = useState(null)
  const [error, setError] = useState('')
  const [notice, setNotice] = useState({ audience: 'all', title: '', message: '' })
  const [sending, setSending] = useState(false)

  const load = () => {
    setError('')
    api.adminStats().then(setStats).catch((e) => setError(e.message))
  }

  useEffect(load, [])

  const broadcast = async (e) => {
    e.preventDefault()
    if (!window.confirm(`Send this announcement to ${notice.audience === 'all' ? 'all users' : `all ${notice.audience}`}?`)) return
    setSending(true)
    try {
      const res = await api.adminBroadcast({ ...notice, title: notice.title.trim(), message: notice.message.trim() })
      toast.success(res.message)
      setNotice({ ...notice, title: '', message: '' })
    } catch (err) {
      toast.error(err.message)
    } finally {
      setSending(false)
    }
  }

  if (error)
    return (
      <div className="alert alert-error">
        {error}{' '}
        <button type="button" className="link-btn" onClick={load}>
          Retry
        </button>
      </div>
    )
  if (!stats) return <Loader />

  const maxMethod = Math.max(1, ...stats.payments_by_method.map((m) => Number(m.amount)))
  const cards = [
    { label: 'Customers', value: stats.total_customers, to: '/admin/users?role=customer' },
    { label: 'Sellers', value: stats.total_sellers, to: '/admin/users?role=seller' },
    { label: 'Inactive users', value: stats.inactive_users, to: '/admin/users?status=inactive' },
    { label: 'Live products', value: `${stats.live_products} / ${stats.total_products}`, to: '/admin/products?status=live' },
    { label: 'Blocked products', value: stats.blocked_products, to: '/admin/products?status=blocked' },
    { label: 'Out of stock', value: stats.out_of_stock_products },
    { label: 'Total orders', value: stats.total_orders, to: '/admin/orders' },
    { label: 'Gross sales', value: formatINR(stats.gross_sales) },
    { label: 'Refunded', value: formatINR(stats.total_refunded) },
    { label: 'Coupon discounts', value: formatINR(stats.total_discounts), to: '/admin/coupons' },
    { label: 'COD to collect', value: formatINR(stats.cod_pending_amount), to: '/admin/orders?payment_method=cod&payment_status=pending' },
  ]

  return (
    <div>
      <div className="page-head">
        <h1>Admin dashboard</h1>
        <div className="chips">
          {Object.entries(stats.orders_by_status).map(([status, count]) => (
            <Link key={status} to={`/admin/orders?status=${status}`} className="chip">
              {status.charAt(0).toUpperCase() + status.slice(1)}: <strong>{count}</strong>
            </Link>
          ))}
        </div>
      </div>

      <div className="stats-grid">
        {cards.map((c) =>
          c.to ? (
            <Link key={c.label} to={c.to} className="card stat">
              <span className="muted small">{c.label}</span>
              <strong>{c.value}</strong>
            </Link>
          ) : (
            <div key={c.label} className="card stat">
              <span className="muted small">{c.label}</span>
              <strong>{c.value}</strong>
            </div>
          ),
        )}
      </div>

      <div className="admin-grid">
        <div className="card">
          <div className="page-head">
            <h3>Recent orders</h3>
            <Link to="/admin/orders" className="small">
              View all →
            </Link>
          </div>
          {stats.recent_orders.length === 0 ? (
            <p className="muted">No orders yet.</p>
          ) : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Order</th>
                    <th>Buyer</th>
                    <th>Payment</th>
                    <th className="right">Total</th>
                    <th>Status</th>
                  </tr>
                </thead>
                <tbody>
                  {stats.recent_orders.map((o) => (
                    <tr key={o.id}>
                      <td>
                        <Link to={`/admin/orders?q=${o.id}`}>#{o.id}</Link>
                        <div className="muted small">{formatDate(o.created_at)}</div>
                      </td>
                      <td>
                        {o.buyer_name}
                        <div className="muted small">{o.buyer_email}</div>
                      </td>
                      <td>
                        <div className="small">{PAYMENT_LABELS[o.payment_method]}</div>
                        <PaymentStatusBadge status={o.payment_status} />
                      </td>
                      <td className="right">{formatINR(o.total_amount)}</td>
                      <td>
                        <StatusBadge status={o.status} />
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <div className="stack">
          <div className="card">
            <h3>Payments by method</h3>
            {stats.payments_by_method.map((m) => (
              <div key={m.method} className="method-row">
                <div className="row small">
                  <span>
                    {PAYMENT_LABELS[m.method]} <span className="muted">· {m.orders} order{m.orders === 1 ? '' : 's'}</span>
                  </span>
                  <strong>{formatINR(m.amount)}</strong>
                </div>
                <div className="bar">
                  <span style={{ width: `${(Number(m.amount) / maxMethod) * 100}%` }} />
                </div>
              </div>
            ))}
          </div>

          <form className="card" onSubmit={broadcast}>
            <h3>Send announcement</h3>
            <label>
              Audience
              <select value={notice.audience} onChange={(e) => setNotice({ ...notice, audience: e.target.value })}>
                <option value="all">All customers & sellers</option>
                <option value="customers">Customers only</option>
                <option value="sellers">Sellers only</option>
              </select>
            </label>
            <label>
              Title
              <input required minLength={3} maxLength={150} value={notice.title} onChange={(e) => setNotice({ ...notice, title: e.target.value })} placeholder="e.g. Diwali Sale is live!" />
            </label>
            <label>
              Message
              <textarea required minLength={3} maxLength={500} rows={3} value={notice.message} onChange={(e) => setNotice({ ...notice, message: e.target.value })} />
            </label>
            <button className="btn btn-primary btn-block" disabled={sending}>
              {sending ? 'Sending...' : 'Send notification'}
            </button>
          </form>
        </div>
      </div>
    </div>
  )
}
