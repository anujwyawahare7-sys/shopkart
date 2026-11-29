import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../api/client'
import Loader, { EmptyState } from '../components/Loader'
import ProductImage from '../components/ProductImage'
import ProductReviews from '../components/ProductReviews'
import { RatingSummary } from '../components/StarRating'
import WishlistButton from '../components/WishlistButton'
import { useAuth } from '../context/AuthContext'
import { useCart } from '../context/CartContext'
import { useToast } from '../context/ToastContext'
import { formatINR } from '../utils/format'

export default function ProductDetail() {
  const { id } = useParams()
  const [product, setProduct] = useState(null)
  const [error, setError] = useState('')
  const [qty, setQty] = useState(1)
  const [busy, setBusy] = useState(false)
  const { user } = useAuth()
  const { addItem } = useCart()
  const toast = useToast()
  const navigate = useNavigate()

  useEffect(() => {
    setProduct(null)
    setError('')
    api.product(id).then(setProduct).catch((e) => setError(e.message))
  }, [id])

  const refreshRating = () => {
    api.product(id).then(setProduct).catch(() => {})
  }

  if (error) {
    return (
      <EmptyState title="Product not found">
        <p className="muted">This product may have been removed or is no longer available.</p>
        <Link to="/" className="btn btn-primary">
          Back to shop
        </Link>
      </EmptyState>
    )
  }
  if (!product) return <Loader />

  const out = product.stock === 0

  const add = async (buyNow) => {
    if (!user) {
      navigate('/login', { state: { from: `/products/${id}` } })
      return
    }
    setBusy(true)
    try {
      await addItem(product.id, qty)
      if (buyNow) navigate('/cart')
      else toast.success(`Added ${qty} x "${product.name}" to cart`)
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <>
    <div className="card product-detail">
      <ProductImage src={product.image_url} name={product.name} className="large" />
      <div className="product-info">
        <Link to={`/?category=${encodeURIComponent(product.category)}`} className="muted small">
          {product.category}
        </Link>
        <h1>{product.name}</h1>
        <div className="muted">Sold by {product.seller_name}</div>
        <a href="#reviews" className="rating-link">
          <RatingSummary avg={product.rating_avg} count={product.rating_count} />
        </a>
        <div className="price large">{formatINR(product.price)}</div>
        <div className="muted small">Inclusive of all taxes</div>
        {out ? (
          <span className="stock out">Out of stock</span>
        ) : (
          <span className={`stock ${product.stock <= 5 ? 'low' : 'ok'}`}>
            {product.stock <= 5 ? `Hurry, only ${product.stock} left!` : `${product.stock} in stock`}
          </span>
        )}
        <p className="description">{product.description || 'No description provided.'}</p>

        {(!user || user.role === 'customer') && !out && (
          <div className="buy-row">
            <label className="qty">
              Qty
              <select value={qty} onChange={(e) => setQty(Number(e.target.value))}>
                {Array.from({ length: Math.min(product.stock, 10) }, (_, i) => i + 1).map((n) => (
                  <option key={n} value={n}>
                    {n}
                  </option>
                ))}
              </select>
            </label>
            <button className="btn btn-ghost" disabled={busy} onClick={() => add(false)}>
              Add to cart
            </button>
            <button className="btn btn-primary" disabled={busy} onClick={() => add(true)}>
              Buy now
            </button>
            <WishlistButton productId={product.id} variant="button" />
          </div>
        )}
        {user?.role === 'customer' && out && (
          <div className="buy-row">
            <WishlistButton productId={product.id} variant="button" />
          </div>
        )}
        {user?.role === 'seller' && user.id === product.seller_id && (
          <Link to={`/seller/products/${product.id}/edit`} className="btn btn-ghost">
            Edit this product
          </Link>
        )}
      </div>
    </div>
    <ProductReviews productId={product.id} onRatingChange={refreshRating} />
    </>
  )
}
