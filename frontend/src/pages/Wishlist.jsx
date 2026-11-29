import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import Loader, { EmptyState } from '../components/Loader'
import ProductImage from '../components/ProductImage'
import { RatingSummary } from '../components/StarRating'
import { useCart } from '../context/CartContext'
import { useToast } from '../context/ToastContext'
import { useWishlist } from '../context/WishlistContext'
import { formatINR } from '../utils/format'

export default function Wishlist() {
  const [items, setItems] = useState(null)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)
  const { addItem } = useCart()
  const wishlist = useWishlist()
  const toast = useToast()

  useEffect(() => {
    api.wishlist().then(setItems).catch((e) => setError(e.message))
  }, [])

  const remove = async (productId, quiet = false) => {
    if (wishlist.has(productId)) await wishlist.toggle(productId)
    setItems((list) => list.filter((i) => i.product.id !== productId))
    if (!quiet) toast.success('Removed from your wishlist')
  }

  const moveToCart = async (product) => {
    setBusyId(product.id)
    try {
      await addItem(product.id, 1)
      await remove(product.id, true)
      toast.success(`Moved "${product.name}" to your cart`)
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const onRemove = async (productId) => {
    setBusyId(productId)
    try {
      await remove(productId)
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusyId(null)
    }
  }

  if (error) return <div className="alert alert-error">{error}</div>
  if (!items) return <Loader />
  if (items.length === 0) {
    return (
      <EmptyState title="Your wishlist is empty">
        <p className="muted">Tap the heart on any product to save it for later.</p>
        <Link to="/" className="btn btn-primary">
          Browse products
        </Link>
      </EmptyState>
    )
  }

  return (
    <div>
      <h1>My Wishlist</h1>
      <p className="muted">
        {items.length} saved item{items.length > 1 ? 's' : ''}
      </p>
      <div className="card">
        {items.map(({ id, product }) => {
          const out = product.stock === 0
          return (
            <div className="cart-item" key={id}>
              <Link to={`/products/${product.id}`}>
                <ProductImage src={product.image_url} name={product.name} className="thumb" />
              </Link>
              <div className="cart-item-info">
                <Link to={`/products/${product.id}`}>
                  <strong>{product.name}</strong>
                </Link>
                <RatingSummary avg={product.rating_avg} count={product.rating_count} />
                <span className="muted small">by {product.seller_name}</span>
                <strong>{formatINR(product.price)}</strong>
                {out && <span className="stock out">Out of stock</span>}
              </div>
              <div className="cart-item-actions">
                <button className="btn btn-primary btn-sm" disabled={out || busyId === product.id} onClick={() => moveToCart(product)}>
                  Move to cart
                </button>
                <button className="link-btn danger small" disabled={busyId === product.id} onClick={() => onRemove(product.id)}>
                  Remove
                </button>
              </div>
            </div>
          )
        })}
      </div>
    </div>
  )
}
