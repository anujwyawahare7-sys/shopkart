import { Fragment, useCallback, useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { api } from '../../api/client'
import Loader, { EmptyState } from '../../components/Loader'
import ProductImage from '../../components/ProductImage'
import { useToast } from '../../context/ToastContext'
import { formatINR } from '../../utils/format'
import Pager from './Pager'

function productStatus(p) {
  if (p.is_blocked) return { label: 'Blocked', cls: 'badge-blocked' }
  if (!p.is_active) return { label: 'Hidden by seller', cls: 'badge-pay-cancelled' }
  if (p.stock === 0) return { label: 'Out of stock', cls: 'badge-shipped' }
  return { label: 'Live', cls: 'badge-active' }
}

export default function AdminProducts() {
  const toast = useToast()
  const [params, setParams] = useSearchParams()
  const [data, setData] = useState(null)
  const [search, setSearch] = useState(params.get('q') || '')
  const [busyId, setBusyId] = useState(null)
  const [blocking, setBlocking] = useState(null)
  const [reason, setReason] = useState('')
  const key = params.toString()

  const load = useCallback(() => {
    setData(null)
    api
      .adminProducts({
        q: params.get('q') || undefined,
        status: params.get('status') || undefined,
        page: Number(params.get('page')) || 1,
      })
      .then(setData)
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

  const moderate = async (p, body) => {
    setBusyId(p.id)
    try {
      const updated = await api.adminModerateProduct(p.id, body)
      setData((d) => ({ ...d, items: d.items.map((x) => (x.id === updated.id ? updated : x)) }))
      toast.success(updated.is_blocked ? 'Product blocked' : 'Product unblocked')
      setBlocking(null)
      setReason('')
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const unblock = (p) => {
    if (window.confirm(`Unblock "${p.name}"? It will be visible in the store again (if the seller has it published).`)) {
      moderate(p, { is_blocked: false })
    }
  }

  return (
    <div>
      <h1>Products</h1>
      <div className="toolbar">
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault()
            setFilter('q', search.trim())
          }}
        >
          <input type="search" placeholder="Search product or seller" value={search} maxLength={100} onChange={(e) => setSearch(e.target.value)} />
          <button className="btn btn-ghost">Search</button>
        </form>
        <div className="chips" style={{ margin: 0 }}>
          {[
            ['', 'All'],
            ['live', 'Live'],
            ['hidden', 'Hidden'],
            ['blocked', 'Blocked'],
          ].map(([value, label]) => (
            <button key={label} className={`chip ${(params.get('status') || '') === value ? 'active' : ''}`} onClick={() => setFilter('status', value)}>
              {label}
            </button>
          ))}
        </div>
      </div>

      {!data ? (
        <Loader />
      ) : data.items.length === 0 ? (
        <EmptyState title="No products found" />
      ) : (
        <>
          <div className="card table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Product</th>
                  <th>Seller</th>
                  <th>Category</th>
                  <th className="right">Price</th>
                  <th className="right">Stock</th>
                  <th>Status</th>
                  <th className="right">Action</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((p) => {
                  const s = productStatus(p)
                  return (
                    <Fragment key={p.id}>
                    <tr className={p.is_blocked ? 'inactive' : ''}>
                      <td>
                        <div className="product-cell">
                          <ProductImage src={p.image_url} name={p.name} className="thumb small" />
                          {p.is_active && !p.is_blocked ? <Link to={`/products/${p.id}`}>{p.name}</Link> : <span>{p.name}</span>}
                        </div>
                      </td>
                      <td className="small">{p.seller_name}</td>
                      <td className="small">{p.category}</td>
                      <td className="right">{formatINR(p.price)}</td>
                      <td className="right">{p.stock}</td>
                      <td>
                        <span className={`badge ${s.cls}`}>{s.label}</span>
                      </td>
                      <td className="right">
                        {p.is_blocked ? (
                          <button className="btn btn-sm btn-ghost" disabled={busyId === p.id} onClick={() => unblock(p)}>
                            Unblock
                          </button>
                        ) : (
                          <button
                            className="btn btn-sm btn-danger"
                            disabled={busyId === p.id}
                            onClick={() => {
                              setBlocking(blocking === p.id ? null : p.id)
                              setReason('')
                            }}
                          >
                            {blocking === p.id ? 'Close' : 'Block'}
                          </button>
                        )}
                      </td>
                    </tr>
                    {blocking === p.id && !p.is_blocked && (
                      <tr className="expanded">
                        <td colSpan={7}>
                          <form
                            className="inline-form"
                            onSubmit={(e) => {
                              e.preventDefault()
                              moderate(p, { is_blocked: true, reason: reason.trim() || null })
                            }}
                          >
                            <label style={{ flex: 3 }}>
                              Reason (optional, sent to the seller)
                              <input autoFocus maxLength={200} value={reason} onChange={(e) => setReason(e.target.value)} placeholder="e.g. Listing violates marketplace policy" />
                            </label>
                            <button className="btn btn-danger btn-sm" disabled={busyId === p.id}>
                              Block product
                            </button>
                          </form>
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
