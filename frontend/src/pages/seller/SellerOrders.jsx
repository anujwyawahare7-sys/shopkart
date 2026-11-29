import { useCallback, useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import Loader, { EmptyState, StatusBadge } from '../../components/Loader'
import { refreshNotifications } from '../../components/NotificationBell'
import { useAuth } from '../../context/AuthContext'
import { useToast } from '../../context/ToastContext'
import { formatDate, formatINR, PAYMENT_LABELS, RETURN_STATUS_LABELS } from '../../utils/format'

const FILTERS = ['', 'placed', 'shipped', 'delivered', 'returned', 'cancelled']
const NEXT = {
  placed: [
    { status: 'shipped', label: 'Mark shipped', cls: 'btn-primary' },
    { status: 'cancelled', label: 'Cancel', cls: 'btn-danger', confirm: 'Cancel this item? The buyer will be refunded (if already paid).' },
  ],
  shipped: [{ status: 'delivered', label: 'Mark delivered', cls: 'btn-primary' }],
}

export default function SellerOrders() {
  const toast = useToast()
  const { refreshUser } = useAuth()
  const [filter, setFilter] = useState('')
  const [items, setItems] = useState(null)
  const [busyId, setBusyId] = useState(null)

  const load = useCallback(() => {
    setItems(null)
    api
      .sellerOrders({ status: filter || undefined })
      .then(setItems)
      .catch((e) => {
        toast.error(e.message)
        setItems([])
      })
  }, [filter, toast])

  useEffect(load, [load])

  const updateStatus = async (item, action) => {
    if (action.confirm && !window.confirm(action.confirm)) return
    setBusyId(item.id)
    try {
      const updated = await api.updateItemStatus(item.id, action.status)
      setItems((list) => list.map((x) => (x.id === updated.id ? updated : x)).filter((x) => !filter || x.status === filter))
      toast.success(`Item marked ${action.status}`)
      if (action.status === 'delivered') refreshUser()
      refreshNotifications()
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div>
      <div className="page-head">
        <h1>Orders</h1>
        <div className="chips">
          {FILTERS.map((f) => (
            <button key={f || 'all'} className={`chip ${filter === f ? 'active' : ''}`} onClick={() => setFilter(f)}>
              {f ? f.charAt(0).toUpperCase() + f.slice(1) : 'All'}
            </button>
          ))}
        </div>
      </div>
      {!items ? (
        <Loader />
      ) : items.length === 0 ? (
        <EmptyState title="No orders here" />
      ) : (
        <div className="stack">
          {items.map((i) => (
            <div key={i.id} className="card seller-order">
              <div className="order-card-head">
                <div>
                  <strong>Order #{i.order_id}</strong>
                  <span className="muted small"> · {formatDate(i.ordered_at)}</span>
                </div>
                <StatusBadge status={i.status} />
              </div>
              <div className="seller-order-body">
                <div>
                  <div className="product-title">{i.product_name}</div>
                  <div className="muted small">
                    {i.quantity} × {formatINR(i.unit_price)} = <strong>{formatINR(i.subtotal)}</strong>
                  </div>
                  <div className="small" style={{ marginTop: 4 }}>
                    {i.payment_method === 'cod' ? (
                      <span className="badge badge-cod">
                        COD{['placed', 'shipped'].includes(i.status) ? ` · Collect ${formatINR(Number(i.subtotal) - Number(i.discount))}` : ''}
                      </span>
                    ) : (
                      <span className="badge badge-pay-paid">Prepaid · {PAYMENT_LABELS[i.payment_method] || 'Wallet'}</span>
                    )}
                    {i.return_request && (
                      <Link to="/seller/returns" className={`badge badge-return-${i.return_request.status}`} style={{ marginLeft: 6 }}>
                        {RETURN_STATUS_LABELS[i.return_request.status]}
                      </Link>
                    )}
                  </div>
                </div>
                <div className="small">
                  <strong>Ship to:</strong> {i.shipping_name} ({i.shipping_phone})
                  <br />
                  {i.shipping_address}
                </div>
                <div className="row">
                  {(NEXT[i.status] || []).map((a) => (
                    <button key={a.status} className={`btn btn-sm ${a.cls}`} disabled={busyId === i.id} onClick={() => updateStatus(i, a)}>
                      {a.label}
                    </button>
                  ))}
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
