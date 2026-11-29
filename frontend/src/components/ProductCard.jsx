import { Link } from 'react-router-dom'
import { formatINR } from '../utils/format'
import ProductImage from './ProductImage'
import { RatingSummary } from './StarRating'
import WishlistButton from './WishlistButton'

const canTilt = () => window.matchMedia('(hover: hover) and (prefers-reduced-motion: no-preference)').matches

function tilt(e) {
  if (e.pointerType !== 'mouse' || !canTilt()) return
  const el = e.currentTarget
  const r = el.getBoundingClientRect()
  const px = (e.clientX - r.left) / r.width
  const py = (e.clientY - r.top) / r.height
  el.style.setProperty('--ry', `${(px - 0.5) * 10}deg`)
  el.style.setProperty('--rx', `${(0.5 - py) * 10}deg`)
  el.style.setProperty('--gx', `${px * 100}%`)
  el.style.setProperty('--gy', `${py * 100}%`)
}

function resetTilt(e) {
  e.currentTarget.style.setProperty('--rx', '0deg')
  e.currentTarget.style.setProperty('--ry', '0deg')
}

export default function ProductCard({ product, onAdd, adding, index = 0 }) {
  const out = product.stock === 0
  return (
    <div className="card product-card" style={{ '--i': index }} onPointerMove={tilt} onPointerLeave={resetTilt}>
      <WishlistButton productId={product.id} />
      <Link to={`/products/${product.id}`} className="product-card-link">
        <div className="product-media">
          <ProductImage src={product.image_url} name={product.name} />
        </div>
        <div className="product-card-body">
          <span className="muted small">{product.category}</span>
          <h3 className="product-title">{product.name}</h3>
          <RatingSummary avg={product.rating_avg} count={product.rating_count} />
          <div className="price">{formatINR(product.price)}</div>
          <div className="muted small">by {product.seller_name}</div>
          {out ? (
            <span className="stock out">Out of stock</span>
          ) : product.stock <= 5 ? (
            <span className="stock low">Only {product.stock} left</span>
          ) : (
            <span className="stock ok">In stock</span>
          )}
        </div>
      </Link>
      {onAdd && (
        <button className="btn btn-primary btn-block" disabled={out || adding} onClick={(e) => onAdd(product, e.currentTarget)}>
          {adding ? 'Adding...' : out ? 'Unavailable' : 'Add to cart'}
        </button>
      )}
    </div>
  )
}
