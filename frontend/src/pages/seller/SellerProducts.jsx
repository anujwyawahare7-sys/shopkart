import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../../api/client'
import Loader, { EmptyState } from '../../components/Loader'
import ProductImage from '../../components/ProductImage'
import { useToast } from '../../context/ToastContext'
import { formatINR } from '../../utils/format'

export default function SellerProducts() {
  const toast = useToast()
  const [products, setProducts] = useState(null)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)
  const [stockEdit, setStockEdit] = useState(null) // { id, value }

  useEffect(() => {
    api.sellerProducts().then(setProducts).catch((e) => setError(e.message))
  }, [])

  const replace = (p) => setProducts((list) => list.map((x) => (x.id === p.id ? p : x)))

  const toggleActive = async (p) => {
    setBusyId(p.id)
    try {
      replace(await api.updateProduct(p.id, { is_active: !p.is_active }))
      toast.success(p.is_active ? 'Product hidden from store' : 'Product is live again')
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const saveStock = async (e, p) => {
    e.preventDefault()
    const stock = Number(stockEdit.value)
    if (stockEdit.value === '' || !Number.isInteger(stock) || stock < 0 || stock > 100000) {
      toast.error('Stock must be a whole number between 0 and 1,00,000')
      return
    }
    setBusyId(p.id)
    try {
      replace(await api.updateProduct(p.id, { stock }))
      toast.success('Stock updated')
      setStockEdit(null)
    } catch (err) {
      toast.error(err.message)
    } finally {
      setBusyId(null)
    }
  }

  if (error) return <div className="alert alert-error">{error}</div>
  if (!products) return <Loader />

  return (
    <div>
      <div className="page-head">
        <h1>My Products</h1>
        <Link to="/seller/products/new" className="btn btn-primary">
          + Add product
        </Link>
      </div>
      {products.length === 0 ? (
        <EmptyState title="No products yet">
          <p className="muted">Add your first product to start selling.</p>
          <Link to="/seller/products/new" className="btn btn-primary">
            Add product
          </Link>
        </EmptyState>
      ) : (
        <div className="card table-wrap">
          <table className="table">
            <thead>
              <tr>
                <th>Product</th>
                <th>Category</th>
                <th className="right">Price</th>
                <th className="right">Stock</th>
                <th>Status</th>
                <th className="right">Actions</th>
              </tr>
            </thead>
            <tbody>
              {products.map((p) => (
                <tr key={p.id} className={p.is_active && !p.is_blocked ? '' : 'inactive'}>
                  <td>
                    <div className="product-cell">
                      <ProductImage src={p.image_url} name={p.name} className="thumb small" />
                      {p.is_active && !p.is_blocked ? <Link to={`/products/${p.id}`}>{p.name}</Link> : <span>{p.name}</span>}
                    </div>
                  </td>
                  <td>{p.category}</td>
                  <td className="right">{formatINR(p.price)}</td>
                  <td className={`right ${p.stock === 0 ? 'text-error' : p.stock <= 5 ? 'text-warning' : ''}`}>
                    {stockEdit?.id === p.id ? (
                      <form className="stock-edit" onSubmit={(e) => saveStock(e, p)}>
                        <input
                          type="number"
                          min="0"
                          max="100000"
                          step="1"
                          required
                          autoFocus
                          aria-label={`Stock for ${p.name}`}
                          value={stockEdit.value}
                          onChange={(e) => setStockEdit({ id: p.id, value: e.target.value })}
                          onKeyDown={(e) => e.key === 'Escape' && setStockEdit(null)}
                        />
                        <button className="btn btn-primary btn-sm" disabled={busyId === p.id}>
                          Save
                        </button>
                        <button type="button" className="link-btn" onClick={() => setStockEdit(null)}>
                          Cancel
                        </button>
                      </form>
                    ) : (
                      p.stock
                    )}
                  </td>
                  <td>
                    {p.is_blocked ? (
                      <span className="badge badge-blocked" title="Removed by the ShopKart team. Check your notifications for details.">
                        Blocked by admin
                      </span>
                    ) : (
                      <span className={`badge ${p.is_active ? 'badge-delivered' : 'badge-cancelled'}`}>{p.is_active ? 'Live' : 'Hidden'}</span>
                    )}
                  </td>
                  <td className="right actions">
                    <button className="link-btn" disabled={busyId === p.id} onClick={() => setStockEdit({ id: p.id, value: String(p.stock) })}>
                      Stock
                    </button>
                    <Link to={`/seller/products/${p.id}/edit`}>Edit</Link>
                    <button className={`link-btn ${p.is_active ? 'danger' : ''}`} disabled={busyId === p.id} onClick={() => toggleActive(p)}>
                      {p.is_active ? 'Hide' : 'Publish'}
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
