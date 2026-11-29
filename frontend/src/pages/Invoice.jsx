import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'
import Loader, { EmptyState } from '../components/Loader'
import { useAuth } from '../context/AuthContext'
import { formatDay, formatINR, PAYMENT_LABELS, STATUS_LABELS } from '../utils/format'

const invoiceNumber = (order) => {
  const d = new Date(order.created_at)
  return `INV-${d.getFullYear()}${String(d.getMonth() + 1).padStart(2, '0')}-${String(order.id).padStart(6, '0')}`
}

export default function Invoice() {
  const { id } = useParams()
  const { user } = useAuth()
  const [order, setOrder] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    api.order(id).then(setOrder).catch((e) => setError(e.message))
  }, [id])

  if (error) {
    return (
      <EmptyState title="Invoice not available">
        <Link to="/orders" className="btn btn-primary">
          Back to orders
        </Link>
      </EmptyState>
    )
  }
  if (!order) return <Loader />

  const sellers = [...new Set(order.items.map((i) => i.seller_name))]
  const refunded = Number(order.refunded_amount)
  const discount = Number(order.discount_amount)

  return (
    <div className="invoice-page">
      <div className="row no-print invoice-actions">
        <Link to={`/orders/${order.id}`} className="muted">
          ← Back to order
        </Link>
        <button className="btn btn-primary btn-sm" onClick={() => window.print()}>
          Print / Save as PDF
        </button>
      </div>

      <article className="card invoice">
        <header className="invoice-head">
          <div>
            <div className="brand">ShopKart</div>
            <div className="muted small">Order invoice</div>
          </div>
          <div className="right">
            <div>
              <strong>{invoiceNumber(order)}</strong>
            </div>
            <div className="small">Order #{order.id}</div>
            <div className="small">Date: {formatDay(order.created_at)}</div>
          </div>
        </header>

        <section className="invoice-parties">
          <div>
            <div className="muted small">Billed &amp; shipped to</div>
            <strong>{order.shipping_name}</strong>
            <div className="small">{order.shipping_address}</div>
            <div className="small">Phone: {order.shipping_phone}</div>
            {user?.email && <div className="small">{user.email}</div>}
          </div>
          <div>
            <div className="muted small">Sold by</div>
            {sellers.map((s) => (
              <div key={s}>
                <strong>{s}</strong>
              </div>
            ))}
            <div className="small">via ShopKart Marketplace</div>
          </div>
        </section>

        <div className="table-wrap">
          <table className="table invoice-table">
            <thead>
              <tr>
                <th>#</th>
                <th>Item</th>
                <th>Seller</th>
                <th className="right">Qty</th>
                <th className="right">Unit price</th>
                <th className="right">Discount</th>
                <th className="right">Amount</th>
              </tr>
            </thead>
            <tbody>
              {order.items.map((item, idx) => {
                const inactive = ['cancelled', 'returned'].includes(item.status)
                return (
                  <tr key={item.id} className={inactive ? 'inactive' : ''}>
                    <td>{idx + 1}</td>
                    <td>
                      {item.product_name}
                      {inactive && <div className="muted small">{STATUS_LABELS[item.status]}</div>}
                    </td>
                    <td>{item.seller_name}</td>
                    <td className="right">{item.quantity}</td>
                    <td className="right">{formatINR(item.unit_price)}</td>
                    <td className="right">{Number(item.discount) > 0 ? `−${formatINR(item.discount)}` : '—'}</td>
                    <td className="right">{formatINR(Number(item.subtotal) - Number(item.discount))}</td>
                  </tr>
                )
              })}
            </tbody>
          </table>
        </div>

        <section className="invoice-totals">
          <div className="summary-row">
            <span>Items total</span>
            <span>{formatINR(order.subtotal_amount)}</span>
          </div>
          {discount > 0 && (
            <div className="summary-row">
              <span>Coupon discount ({order.coupon_code})</span>
              <span>−{formatINR(discount)}</span>
            </div>
          )}
          <div className="summary-row">
            <span>Delivery</span>
            <span>FREE</span>
          </div>
          <div className="summary-row total">
            <span>Grand total</span>
            <span>{formatINR(order.total_amount)}</span>
          </div>
          {refunded > 0 && (
            <>
              <div className="summary-row">
                <span>Refunded</span>
                <span>−{formatINR(refunded)}</span>
              </div>
              <div className="summary-row total">
                <span>Net amount</span>
                <span>{formatINR(Number(order.total_amount) - refunded)}</span>
              </div>
            </>
          )}
          <div className="muted small">All prices are inclusive of applicable taxes.</div>
        </section>

        <footer className="invoice-foot small">
          <div>
            Payment: {order.payment_summary || PAYMENT_LABELS[order.payment_method]}
            {order.payment_reference ? ` · Txn ${order.payment_reference}` : ''}
          </div>
          <div className="muted">This is a computer generated invoice from a demo store and does not require a signature.</div>
        </footer>
      </article>
    </div>
  )
}
