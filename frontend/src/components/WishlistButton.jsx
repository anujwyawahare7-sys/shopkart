import { useState } from 'react'
import { useWishlist } from '../context/WishlistContext'
import { useToast } from '../context/ToastContext'

export default function WishlistButton({ productId, variant = 'icon' }) {
  const wishlist = useWishlist()
  const toast = useToast()
  const [busy, setBusy] = useState(false)
  if (!wishlist?.enabled) return null
  const saved = wishlist.has(productId)

  const onClick = async (e) => {
    e.preventDefault()
    e.stopPropagation()
    setBusy(true)
    try {
      const added = await wishlist.toggle(productId)
      toast.success(added ? 'Saved to your wishlist' : 'Removed from your wishlist')
    } catch (err) {
      toast.error(err.message)
    } finally {
      setBusy(false)
    }
  }

  const label = saved ? 'Remove from wishlist' : 'Save to wishlist'
  if (variant === 'button') {
    return (
      <button type="button" className={`btn btn-ghost wishlist-btn${saved ? ' saved' : ''}`} onClick={onClick} disabled={busy} aria-pressed={saved}>
        {saved ? '♥ Wishlisted' : '♡ Wishlist'}
      </button>
    )
  }
  return (
    <button
      type="button"
      className={`heart-btn${saved ? ' saved' : ''}`}
      onClick={onClick}
      disabled={busy}
      aria-label={label}
      aria-pressed={saved}
      title={label}
    >
      {saved ? '♥' : '♡'}
    </button>
  )
}
