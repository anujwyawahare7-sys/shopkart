import { Fragment, useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../../api/client'
import Loader, { EmptyState, PaymentStatusBadge, StatusBadge } from '../../components/Loader'
import { useToast } from '../../context/ToastContext'
import { formatDate, formatINR, PAYMENT_LABELS, refundDestination } from '../../utils/format'
import Pager from './Pager'

const ORDER_STATUSES = ['placed', 'processing', 'completed', 'cancelled']
const PAYMENT_STATUSES = { pending: 'Pending (COD)', paid: 'Paid', partially_refunded: 'Partially refunded', refunded: 'Refunded', cancelled: 'Not charged' }

export default function AdminOrders() {
  const toast = useToast()
  const [params, setParams] = useSearchParams()
  const [data, setData] = useState(null)
  const [search, setSearch] = useState(params.get('q') || '')
  const [open, setOpen] = useState(null)
  const [busyId, setBusyId] = useState(null)
  const key = params.toString()

  const load = useCallback(() => {
    setData(null)
    api
      .adminOrders({
        q: params.get('q') || undefined,
        status: params.get('status') || undefined,
        payment_method: params.get('payment_method') || undefined,
        payment_status: params.get('payment_status') || undefined,
        page: Number(params.get('page')) || 1,
      })
      .then((d) => {
        setData(d)
        if (d.items.length === 1) setOpen(d.items[0].id)
      })
      .catch((e) => {
        toast.error(e.message)
        setData({ items: [], total: 0, page: 1, pages: 1 })
      })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, toast])

  useEffect(load, [load])

  const setFilter = (name, value) => {
    const next = new URLSearchParams(params)
    if (value) next.set(name, value)
    else next.delete(name)
    if (name !== 'page') next.delete('page')
    setParams(next)
  }

  const cancel = async (o) => {
    const refund =
      o.payment_method === 'cod'
        ? 'No payment was collected (COD).'
        : `Paid items will be refunded to ${refundDestination(o)}.`
    if (!window.confirm(`Cancel all undelivered items in order #${o.id}? ${refund} The buyer and sellers will be notified.`)) return
    setBusyId(o.id)
    try {
      const updated = await api.adminCancelOrder(o.id)
      setData((d) => ({ ...d, items: d.items.map((x) => (x.id === updated.id ? updated : x)) }))
      toast.success(`Order #${o.id} cancelled`)
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div>
      <h1>Orders</h1>
      <div className="toolbar">
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault()
            setFilter('q', search.trim())
          }}
        >
          <input type="search" placeholder="Order #, buyer name or email" value={search} maxLength={100} onChange={(e) => setSearch(e.target.value)} />
          <button className="btn btn-ghost">Search</button>
        </form>
        <select value={params.get('status') || ''} onChange={(e) => setFilter('status', e.target.value)} aria-label="Order status">
          <option value="">Any order status</option>
          {ORDER_STATUSES.map((s) => (
            <option key={s} value={s}>
              {s.charAt(0).toUpperCase() + s.slice(1)}
            </option>
          ))}
        </select>
        <select value={params.get('payment_method') || ''} onChange={(e) => setFilter('payment_method', e.target.value)} aria-label="Payment method">
          <option value="">Any payment method</option>
          {Object.entries(PAYMENT_LABELS).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </select>
        <select value={params.get('payment_status') || ''} onChange={(e) => setFilter('payment_status', e.target.value)} aria-label="Payment status">
          <option value="">Any payment status</option>
          {Object.entries(PAYMENT_STATUSES).map(([v, l]) => (
            <option key={v} value={v}>
              {l}
            </option>
          ))}
        </select>
        {key && (
          <button
            className="link-btn"
            onClick={() => {
              setSearch('')
              setParams(new URLSearchParams())
            }}
          >
            Clear filters
          </button>
        )}
      </div>

      {!data ? (
        <Loader />
      ) : data.items.length === 0 ? (
        <EmptyState title="No orders found" />
      ) : (
        <>
          <div className="card table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Order</th>
                  <th>Buyer</th>
                  <th>Payment</th>
                  <th className="right">Total</th>
                  <th>Status</th>
                  <th className="right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((o) => {
                  const cancellable = o.items.some((i) => ['placed', 'shipped'].includes(i.status))
                  const expanded = open === o.id
                  return (
                    <Fragment key={o.id}>
                      <tr className={expanded ? 'expanded' : ''}>
                        <td>
                          <strong>#{o.id}</strong>
                          <div className="muted small">{formatDate(o.created_at)}</div>
                        </td>
                        <td>
                          {o.buyer_name}
                          <div className="muted small">{o.buyer_email}</div>
                        </td>
                        <td>
                          <div className="small">{o.payment_summary || PAYMENT_LABELS[o.payment_method]}</div>
                          <PaymentStatusBadge status={o.payment_status} />
                        </td>
                        <td className="right">
                          {formatINR(o.total_amount)}
                          {Number(o.refunded_amount) > 0 && <div className="small text-success">−{formatINR(o.refunded_amount)} refunded</div>}
                        </td>
                        <td>
                          <StatusBadge status={o.status} />
                        </td>
                        <td className="right">
                          <div className="actions">
                            <button className="link-btn" onClick={() => setOpen(expanded ? null : o.id)}>
                              {expanded ? 'Hide' : 'Details'}
                            </button>
                            {cancellable && (
                              <button className="link-btn danger" disabled={busyId === o.id} onClick={() => cancel(o)}>
                                Cancel
                              </button>
                            )}
                          </div>
                        </td>
                      </tr>
                      {expanded && (
                        <tr className="expanded">
                          <td colSpan={6}>
                            <div className="grid-2">
                              <div className="order-items-mini">
                                {o.items.map((i) => (
                                  <div key={i.id}>
                                    <span>
                                      {i.product_name} <span className="muted small">× {i.quantity}</span>
                                    </span>
                                    <span className="row" style={{ flexWrap: 'nowrap' }}>
                                      <StatusBadge status={i.status} />
                                      <strong>{formatINR(i.subtotal)}</strong>
                                    </span>
                                  </div>
                                ))}
                              </div>
                              <div className="small">
                                <strong>Ship to:</strong> {o.shipping_name} ({o.shipping_phone})
                                <br />
                                {o.shipping_address}
                                {o.payment_reference && (
                                  <>
                                    <br />
                                    <strong>Transaction ID:</strong> <code>{o.payment_reference}</code>
                                  </>
                                )}
                              </div>
                            </div>
                          </td>
                        </tr>
                      )}
                    </Fragment>
                  )
                })}
              </tbody>
            </table>
          </div>
          <Pager page={data.page} pages={data.pages} total={data.total} onChange={(pg) => setFilter('page', String(pg))} />
        </>
      )}
    </div>
  )
}
