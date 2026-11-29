import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { api } from '../api/client'
import Loader, { EmptyState, PaymentStatusBadge, StatusBadge } from '../components/Loader'
import { refreshNotifications } from '../components/NotificationBell'
import ProductImage from '../components/ProductImage'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { formatDate, formatDay, formatINR, PAYMENT_LABELS, refundDestination, RETURN_REASONS, RETURN_STATUS_LABELS } from '../utils/format'

const STEPS = ['placed', 'shipped', 'delivered']

function ReturnForm({ order, item, onDone, onCancel }) {
  const toast = useToast()
  const [reason, setReason] = useState('')
  const [comment, setComment] = useState('')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      const updated = await api.requestReturn(order.id, item.id, { reason, comment: comment || null })
      toast.success('Return requested. The seller will review it shortly.')
      onDone(updated)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <form className="inline-form return-form" onSubmit={submit}>
      <label>
        Reason for return
        <select required value={reason} onChange={(e) => setReason(e.target.value)}>
          <option value="">Select a reason</option>
          {Object.entries(RETURN_REASONS).map(([value, label]) => (
            <option key={value} value={value}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <label>
        Details (optional)
        <input maxLength={500} value={comment} onChange={(e) => setComment(e.target.value)} placeholder="Tell the seller what went wrong" />
      </label>
      <button className="btn btn-primary btn-sm" disabled={busy}>
        {busy ? 'Submitting...' : 'Submit return'}
      </button>
      <button type="button" className="btn btn-ghost btn-sm" onClick={onCancel} disabled={busy}>
        Cancel
      </button>
      {error && <div className="alert alert-error full">{error}</div>}
    </form>
  )
}

function ReturnStatus({ order, rr }) {
  const toWallet = ['wallet', 'cod'].includes(order.payment_method)
  return (
    <div className={`return-status return-${rr.status}`}>
      <span className={`badge badge-return-${rr.status}`}>{RETURN_STATUS_LABELS[rr.status]}</span>
      <span className="small">
        {RETURN_REASONS[rr.reason] || rr.reason}
        {rr.comment ? ` — “${rr.comment}”` : ''}
      </span>
      {rr.status === 'requested' && <span className="muted small">Waiting for the seller to review your request.</span>}
      {rr.status === 'approved' && (
        <span className="text-success small">
          {formatINR(rr.refund_amount)} refunded {toWallet ? 'to your ShopKart wallet' : `to ${refundDestination(order)}`}.
        </span>
      )}
      {rr.status === 'rejected' && rr.seller_note && <span className="small">Seller&apos;s note: {rr.seller_note}</span>}
    </div>
  )
}

export default function OrderDetail() {
  const { id } = useParams()
  const { refreshUser } = useAuth()
  const toast = useToast()
  const [order, setOrder] = useState(null)
  const [error, setError] = useState('')
  const [cancelling, setCancelling] = useState(false)
  const [returning, setReturning] = useState(null)

  useEffect(() => {
    setOrder(null)
    api.order(id).then(setOrder).catch((e) => setError(e.message))
  }, [id])

  if (error) {
    return (
      <EmptyState title="Order not found">
        <Link to="/orders" className="btn btn-primary">
          Back to orders
        </Link>
      </EmptyState>
    )
  }
  if (!order) return <Loader />

  const canCancel = order.status === 'placed' && order.items.every((i) => ['placed', 'cancelled'].includes(i.status))

  const isCod = order.payment_method === 'cod'
  const isWallet = order.payment_method === 'wallet'
  const now = Date.now()
  const codDue = order.items
    .filter((i) => ['placed', 'shipped'].includes(i.status))
    .reduce((sum, i) => sum + Number(i.subtotal) - Number(i.discount), 0)
  const discount = Number(order.discount_amount)

  const cancel = async () => {
    const note = isCod
      ? 'No payment has been collected for this Cash on Delivery order.'
      : isWallet
        ? 'The amount will be refunded to your wallet instantly.'
        : `The amount will be refunded to ${refundDestination(order)} within 5-7 business days.`
    if (!window.confirm(`Cancel this order? ${note}`)) return
    setCancelling(true)
    try {
      setOrder(await api.cancelOrder(order.id))
      toast.success(isCod ? 'Order cancelled' : isWallet ? 'Order cancelled and refunded to wallet' : 'Order cancelled. Refund initiated.')
      refreshUser()
      refreshNotifications()
    } catch (e) {
      toast.error(e.message)
    } finally {
      setCancelling(false)
    }
  }

  return (
    <div>
      <Link to="/orders" className="muted">
        ← All orders
      </Link>
      <div className="page-head">
        <div>
          <h1>Order #{order.id}</h1>
          <div className="muted">Placed on {formatDate(order.created_at)}</div>
        </div>
        <div className="row">
          {order.status !== 'cancelled' && (
            <Link to={`/orders/${order.id}/invoice`} className="btn btn-ghost btn-sm">
              View invoice
            </Link>
          )}
          <StatusBadge status={order.status} />
        </div>
      </div>

      <div className="cart-layout">
        <div className="stack">
        <div className="card">
          {order.items.map((item) => {
            const windowEnds = item.return_window_ends ? new Date(item.return_window_ends) : null
            const canReturn = item.status === 'delivered' && !item.return_request && windowEnds && windowEnds.getTime() > now
            const steps = item.status === 'returned' ? [...STEPS, 'returned'] : STEPS
            return (
            <div key={item.id} className="order-line">
            <div className="cart-item">
              <ProductImage src={item.product_image_url} name={item.product_name} className="thumb" />
              <div className="cart-item-info">
                {item.product_id ? (
                  <Link to={`/products/${item.product_id}`} className="product-title">
                    {item.product_name}
                  </Link>
                ) : (
                  <span className="product-title">{item.product_name}</span>
                )}
                <div className="muted small">
                  {item.quantity} × {formatINR(item.unit_price)} · Sold by {item.seller_name}
                </div>
                {item.status === 'cancelled' ? (
                  <StatusBadge status="cancelled" />
                ) : (
                  <div className="tracker">
                    {steps.map((s, idx) => (
                      <div key={s} className={`tracker-step ${steps.indexOf(item.status) >= idx ? 'done' : ''} ${s === 'returned' ? 'returned' : ''}`}>
                        <span className="dot" />
                        <span className="small">{s.charAt(0).toUpperCase() + s.slice(1)}</span>
                      </div>
                    ))}
                  </div>
                )}
                {item.status === 'delivered' && windowEnds && !item.return_request && (
                  <span className="muted small">
                    {canReturn ? `Eligible for return till ${formatDay(windowEnds)}` : `Return window closed on ${formatDay(windowEnds)}`}
                  </span>
                )}
              </div>
              <div className="cart-item-actions">
                <strong>{formatINR(item.subtotal)}</strong>
                {Number(item.discount) > 0 && <span className="text-success small">−{formatINR(item.discount)} coupon</span>}
                {canReturn && returning !== item.id && (
                  <button className="btn btn-ghost btn-sm" onClick={() => setReturning(item.id)}>
                    Return item
                  </button>
                )}
                {item.product_id && ['delivered', 'returned'].includes(item.status) && (
                  <Link to={`/products/${item.product_id}#reviews`} className="small">
                    Rate &amp; review
                  </Link>
                )}
              </div>
            </div>
            {returning === item.id && (
              <ReturnForm
                order={order}
                item={item}
                onCancel={() => setReturning(null)}
                onDone={(updated) => {
                  setOrder(updated)
                  setReturning(null)
                  refreshNotifications()
                }}
              />
            )}
            {item.return_request && <ReturnStatus order={order} rr={item.return_request} />}
            </div>
            )
          })}
        </div>

        {order.events?.length > 0 && (
          <div className="card">
            <h3>Order timeline</h3>
            <ol className="timeline">
              {[...order.events].reverse().map((ev) => (
                <li key={ev.id} className={`timeline-item ev-${ev.status}`}>
                  <span className="timeline-dot" aria-hidden="true" />
                  <div>
                    <div>{ev.message}</div>
                    <div className="muted small">{formatDate(ev.created_at)}</div>
                  </div>
                </li>
              ))}
            </ol>
          </div>
        )}
        </div>

        <div className="card checkout">
          <h3>Payment summary</h3>
          {discount > 0 && (
            <>
              <div className="summary-row">
                <span>Items total</span>
                <span>{formatINR(order.subtotal_amount)}</span>
              </div>
              <div className="summary-row text-success">
                <span>Coupon {order.coupon_code}</span>
                <span>−{formatINR(discount)}</span>
              </div>
            </>
          )}
          <div className="summary-row">
            <span>Order total</span>
            <span>{formatINR(order.total_amount)}</span>
          </div>
          {Number(order.refunded_amount) > 0 && (
            <div className="summary-row text-success">
              <span>{isWallet || isCod ? 'Refunded to wallet' : `Refunded to ${PAYMENT_LABELS[order.payment_method]}`}</span>
              <span>{formatINR(order.refunded_amount)}</span>
            </div>
          )}
          <div className="summary-row">
            <span>Payment method</span>
            <span className="right">{order.payment_summary || PAYMENT_LABELS[order.payment_method]}</span>
          </div>
          <div className="summary-row">
            <span>Payment status</span>
            <PaymentStatusBadge status={order.payment_status} />
          </div>
          {order.payment_reference && (
            <div className="summary-row">
              <span>Transaction ID</span>
              <code className="small">{order.payment_reference}</code>
            </div>
          )}
          {isCod && order.payment_status === 'pending' && codDue > 0 && (
            <div className="alert alert-info small">
              Please keep {formatINR(codDue)} ready to pay on delivery (cash or UPI).
            </div>
          )}
          {!isWallet && !isCod && Number(order.refunded_amount) > 0 && (
            <p className="muted small">Refunds to {refundDestination(order)} reflect within 5-7 business days.</p>
          )}
          <h3>Delivering to</h3>
          <p>
            <strong>{order.shipping_name}</strong>
            <br />
            {order.shipping_address}
            <br />
            Phone: {order.shipping_phone}
          </p>
          {canCancel && (
            <button className="btn btn-danger btn-block" onClick={cancel} disabled={cancelling}>
              {cancelling ? 'Cancelling...' : 'Cancel order'}
            </button>
          )}
        </div>
      </div>
    </div>
  )
}
