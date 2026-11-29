import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import Loader, { EmptyState } from '../../components/Loader'
import { refreshNotifications } from '../../components/NotificationBell'
import ProductImage from '../../components/ProductImage'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import { formatDate, formatINR, RETURN_REASONS, RETURN_STATUS_LABELS } from '../../utils/format'

const FILTERS = [
  { value: 'requested', label: 'Pending' },
  { value: 'approved', label: 'Approved' },
  { value: 'rejected', label: 'Rejected' },
  { value: '', label: 'All' },
]

export default function SellerReturns() {
  const toast = useToast()
  const { user, refreshUser } = useAuth()
  const [filter, setFilter] = useState('requested')
  const [list, setList] = useState(null)
  const [busyId, setBusyId] = useState(null)
  const [rejecting, setRejecting] = useState(null)
  const [note, setNote] = useState('')

  const load = useCallback(() => {
    setList(null)
    api
      .sellerReturns({ status: filter || undefined })
      .then(setList)
      .catch((e) => {
        toast.error(e.message)
        setList([])
      })
  }, [filter, toast])

  useEffect(load, [load])

  const replace = (updated) =>
    setList((items) => items.map((x) => (x.id === updated.id ? updated : x)).filter((x) => !filter || x.status === filter))

  const approve = async (rr) => {
    if (!window.confirm(`Approve this return? ${formatINR(rr.item.subtotal)} will be deducted from your wallet and the buyer will be refunded.`)) return
    setBusyId(rr.id)
    try {
      replace(await api.approveReturn(rr.id))
      toast.success('Return approved and buyer refunded')
      refreshUser()
      refreshNotifications()
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const reject = async (e, rr) => {
    e.preventDefault()
    setBusyId(rr.id)
    try {
      replace(await api.rejectReturn(rr.id, note))
      toast.success('Return request declined')
      setRejecting(null)
      setNote('')
      refreshNotifications()
    } catch (err) {
      toast.error(err.message)
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div>
      <div className="page-head">
        <div>
          <h1>Returns</h1>
          <p className="muted small">
            Approving a return deducts the item earnings from your wallet (balance {formatINR(user.wallet_balance)}), restocks the product and refunds the buyer.
          </p>
        </div>
        <div className="chips">
          {FILTERS.map((f) => (
            <button key={f.value || 'all'} className={`chip ${filter === f.value ? 'active' : ''}`} onClick={() => setFilter(f.value)}>
              {f.label}
            </button>
          ))}
        </div>
      </div>
      {!list ? (
        <Loader />
      ) : list.length === 0 ? (
        <EmptyState title={filter === 'requested' ? 'No pending return requests' : 'No returns here'} />
      ) : (
        <div className="stack">
          {list.map((rr) => (
            <div key={rr.id} className="card seller-order">
              <div className="order-card-head">
                <div>
                  <strong>Order #{rr.order_id}</strong>
                  <span className="muted small"> · Requested {formatDate(rr.created_at)} by {rr.buyer_name}</span>
                </div>
                <span className={`badge badge-return-${rr.status}`}>{RETURN_STATUS_LABELS[rr.status]}</span>
              </div>
              <div className="seller-order-body">
                <div className="product-cell">
                  <ProductImage src={rr.item.product_image_url} name={rr.item.product_name} className="thumb small" />
                  <div>
                    {rr.item.product_id ? (
                      <Link to={`/products/${rr.item.product_id}`} className="product-title">
                        {rr.item.product_name}
                      </Link>
                    ) : (
                      <div className="product-title">{rr.item.product_name}</div>
                    )}
                    <div className="muted small">
                      {rr.item.quantity} × {formatINR(rr.item.unit_price)} = <strong>{formatINR(rr.item.subtotal)}</strong>
                    </div>
                  </div>
                </div>
                <div className="small">
                  <strong>Reason:</strong> {RETURN_REASONS[rr.reason] || rr.reason}
                  {rr.comment && (
                    <>
                      <br />
                      <span className="muted">&ldquo;{rr.comment}&rdquo;</span>
                    </>
                  )}
                  {rr.status === 'approved' && (
                    <>
                      <br />
                      <span className="text-success">Buyer refunded {formatINR(rr.refund_amount)}</span>
                    </>
                  )}
                  {rr.status === 'rejected' && rr.seller_note && (
                    <>
                      <br />
                      <span>Your note: {rr.seller_note}</span>
                    </>
                  )}
                </div>
                {rr.status === 'requested' && rejecting !== rr.id && (
                  <div className="row">
                    <button className="btn btn-sm btn-primary" disabled={busyId === rr.id} onClick={() => approve(rr)}>
                      Approve &amp; refund
                    </button>
                    <button className="btn btn-sm btn-ghost" disabled={busyId === rr.id} onClick={() => { setRejecting(rr.id); setNote('') }}>
                      Decline
                    </button>
                  </div>
                )}
              </div>
              {rejecting === rr.id && (
                <form className="inline-form" onSubmit={(e) => reject(e, rr)}>
                  <label>
                    Reason for declining (shared with the buyer)
                    <input required minLength={3} maxLength={300} autoFocus value={note} onChange={(e) => setNote(e.target.value)} />
                  </label>
                  <button className="btn btn-danger btn-sm" disabled={busyId === rr.id}>
                    Decline return
                  </button>
                  <button type="button" className="btn btn-ghost btn-sm" onClick={() => setRejecting(null)}>
                    Cancel
                  </button>
                </form>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
