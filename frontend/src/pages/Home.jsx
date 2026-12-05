import { Fragment, useEffect, useState } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { api } from '../api/client'
import { EmptyState } from '../components/Loader'
import ProductCard from '../components/ProductCard'
import RotatingWord, { prefersReducedMotion } from '../components/RotatingWord'
import { useAuth } from '../context/AuthContext'
import { useCart } from '../context/CartContext'
import { useToast } from '../context/ToastContext'
import { openChat } from '../utils/chat'

const SORTS = [
  { value: 'newest', label: 'Newest first' },
  { value: 'price_asc', label: 'Price: Low to High' },
  { value: 'price_desc', label: 'Price: High to Low' },
  { value: 'rating', label: 'Customer rating' },
  { value: 'name', label: 'Name: A to Z' },
]

const HEADLINE = ['Shop', 'the', 'best', 'of']
const ROTATING_WORDS = ['India', 'Electronics', 'Fashion', 'Home & Kitchen', 'Books', 'Sports']
const PERKS = [
  'Free delivery on every order',
  'UPI, cards, net banking & COD',
  '7-day easy returns',
  'Verified sellers across India',
  'Exclusive coupons at checkout',
  'Secure ShopKart Wallet',
]
const PARTICLES = Array.from({ length: 16 }, (_, i) => ({
  x: `${(i * 37 + 5) % 100}%`,
  s: `${6 + ((i * 7) % 12)}px`,
  d: `${9 + ((i * 5) % 8)}s`,
  delay: `${-((i * 3) % 13)}s`,
  shape: ['dot', 'square', 'ring'][i % 3],
}))
const CATEGORY_ICONS = {
  Electronics: '📱',
  Fashion: '👗',
  'Home & Kitchen': '🍳',
  Books: '📚',
  Beauty: '💄',
  Sports: '🏏',
  Toys: '🧸',
  Grocery: '🛒',
}
const KIRA_PROMPTS = ['Phones under 20k', 'Gift ideas for kids', 'Best rated books']

/** Animates a glowing dot along an arc from the clicked button into the navbar cart icon. */
function flyToCart(fromEl) {
  const target = document.querySelector('.cart-btn')
  if (!fromEl || !target || prefersReducedMotion() || !document.body.animate) return
  const a = fromEl.getBoundingClientRect()
  const b = target.getBoundingClientRect()
  if (!b.width) return
  const dx = b.left + b.width / 2 - (a.left + a.width / 2)
  const dy = b.top + b.height / 2 - (a.top + a.height / 2)
  const cx = dx * 0.15
  const cy = Math.min(dy, 0) - 90
  const frames = Array.from({ length: 17 }, (_, i) => {
    const t = i / 16
    const x = 2 * (1 - t) * t * cx + t * t * dx
    const y = 2 * (1 - t) * t * cy + t * t * dy
    const scale = t < 0.15 ? 1 + t * 2 : 1.3 - t * 0.9
    return { transform: `translate(${x}px, ${y}px) scale(${scale})`, opacity: t > 0.9 ? 0.6 : 1 }
  })
  const dot = document.createElement('div')
  dot.className = 'fly-dot'
  dot.style.left = `${a.left + a.width / 2 - 9}px`
  dot.style.top = `${a.top + a.height / 2 - 9}px`
  document.body.appendChild(dot)
  const anim = dot.animate(frames, { duration: 850, easing: 'cubic-bezier(.45,0,.55,1)' })
  anim.onfinish = () => {
    dot.remove()
    target.classList.remove('cart-bump')
    void target.offsetWidth // restart the bump animation
    target.classList.add('cart-bump')
  }
}

export default function Home() {
  const [params, setParams] = useSearchParams()
  const [categories, setCategories] = useState([])
  const [data, setData] = useState(null)
  const [error, setError] = useState('')
  const [adding, setAdding] = useState(null)
  const [search, setSearch] = useState(params.get('q') || '')
  const { user } = useAuth()
  const { addItem } = useCart()
  const toast = useToast()
  const navigate = useNavigate()

  const filters = {
    q: params.get('q') || '',
    category: params.get('category') || '',
    sort: params.get('sort') || 'newest',
    min_price: params.get('min_price') || '',
    max_price: params.get('max_price') || '',
    in_stock: params.get('in_stock') === 'true',
    page: Number(params.get('page') || 1),
  }

  const update = (changes) => {
    const next = new URLSearchParams(params)
    Object.entries(changes).forEach(([k, v]) => {
      if (v === '' || v === false || v === null || v === undefined) next.delete(k)
      else next.set(k, String(v))
    })
    if (!('page' in changes)) next.delete('page')
    setParams(next)
  }

  useEffect(() => {
    api.categories().then(setCategories).catch(() => {})
  }, [])

  useEffect(() => {
    let active = true
    setData(null)
    setError('')
    api
      .products({ ...filters, in_stock: filters.in_stock || undefined, page_size: 12 })
      .then((d) => active && setData(d))
      .catch((e) => active && setError(e.message))
    return () => {
      active = false
    }
  }, [params.toString()]) // eslint-disable-line react-hooks/exhaustive-deps

  const handleAdd = async (product, sourceEl) => {
    if (!user) {
      navigate('/login', { state: { from: '/' } })
      return
    }
    setAdding(product.id)
    try {
      await addItem(product.id, 1)
      flyToCart(sourceEl)
      toast.success(`Added "${product.name}" to cart`)
    } catch (e) {
      toast.error(e.message)
    } finally {
      setAdding(null)
    }
  }

  const onHeroMove = (e) => {
    const el = e.currentTarget
    const r = el.getBoundingClientRect()
    const x = e.clientX - r.left
    const y = e.clientY - r.top
    el.style.setProperty('--mx', `${x}px`)
    el.style.setProperty('--my', `${y}px`)
    el.style.setProperty('--px', (x / r.width - 0.5).toFixed(3))
    el.style.setProperty('--py', (y / r.height - 0.5).toFixed(3))
  }

  return (
    <div>
      <section className="hero" onPointerMove={onHeroMove}>
        <div className="hero-bg" aria-hidden="true">
          <span className="orb orb-1" />
          <span className="orb orb-2" />
          <span className="orb orb-3" />
          {PARTICLES.map((p, i) => (
            <span key={i} className={`particle ${p.shape}`} style={{ '--x': p.x, '--s': p.s, '--d': p.d, '--delay': p.delay }} />
          ))}
        </div>
        <div className="hero-content">
          <h1 className="hero-title">
            {HEADLINE.map((word, i) => (
              <Fragment key={word}>
                <span className="reveal" style={{ '--i': i }}>
                  {word}
                </span>{' '}
              </Fragment>
            ))}
            <span className="reveal rotator-line" style={{ '--i': HEADLINE.length }}>
              <RotatingWord words={ROTATING_WORDS} />
            </span>
          </h1>
          <p className="reveal" style={{ '--i': 6 }}>
            Discover products from trusted sellers. Secure wallet payments, fast delivery.
          </p>
          <form
            className="search-bar reveal"
            style={{ '--i': 7 }}
            onSubmit={(e) => {
              e.preventDefault()
              update({ q: search.trim() })
            }}
          >
            <input type="search" placeholder="Search for products..." value={search} onChange={(e) => setSearch(e.target.value)} maxLength={100} />
            <button className="btn btn-primary" type="submit">
              Search
            </button>
          </form>
          {user?.role !== 'admin' && (
            <div className="hero-kira reveal" style={{ '--i': 8 }}>
              <span className="hero-kira-label">
                <span aria-hidden="true">✦</span> Ask Kira:
              </span>
              {KIRA_PROMPTS.map((prompt) => (
                <button key={prompt} type="button" className="hero-kira-chip" onClick={() => openChat(prompt)}>
                  {prompt}
                </button>
              ))}
            </div>
          )}
        </div>
      </section>

      <div className="marquee">
        <div className="marquee-track">
          {[0, 1].map((copy) => (
            <ul key={copy} className="marquee-group" aria-hidden={copy === 1 || undefined}>
              {PERKS.map((perk) => (
                <li key={perk}>{perk}</li>
              ))}
            </ul>
          ))}
        </div>
      </div>

      {categories.length > 0 && (
        <nav className="category-tiles" aria-label="Shop by category">
          {categories.map((c, i) => {
            const active = filters.category === c
            return (
              <button
                key={c}
                type="button"
                className={`category-tile${active ? ' active' : ''}`}
                style={{ '--i': i }}
                aria-pressed={active}
                onClick={() => update({ category: active ? '' : c })}
              >
                <span className="category-icon" aria-hidden="true">
                  {CATEGORY_ICONS[c] || '🛍️'}
                </span>
                <span className="category-name">{c}</span>
              </button>
            )
          })}
        </nav>
      )}

      <div className="shop-layout">
        <aside className="card filters">
          <h3>Filters</h3>
          <label>
            Category
            <select value={filters.category} onChange={(e) => update({ category: e.target.value })}>
              <option value="">All categories</option>
              {categories.map((c) => (
                <option key={c} value={c}>
                  {c}
                </option>
              ))}
            </select>
          </label>
          <label>
            Sort by
            <select value={filters.sort} onChange={(e) => update({ sort: e.target.value === 'newest' ? '' : e.target.value })}>
              {SORTS.map((s) => (
                <option key={s.value} value={s.value}>
                  {s.label}
                </option>
              ))}
            </select>
          </label>
          <PriceFilter key={`${filters.min_price}-${filters.max_price}`} min={filters.min_price} max={filters.max_price} onApply={update} />
          <label className="checkbox">
            <input type="checkbox" checked={filters.in_stock} onChange={(e) => update({ in_stock: e.target.checked })} />
            In stock only
          </label>
          <button
            className="btn btn-ghost btn-block"
            onClick={() => {
              setSearch('')
              setParams(new URLSearchParams())
            }}
          >
            Clear filters
          </button>
        </aside>

        <section>
          {error && <div className="alert alert-error">{error}</div>}
          {!data && !error && (
            <div className="product-grid" aria-busy="true" aria-label="Loading products">
              {Array.from({ length: 8 }, (_, i) => (
                <div key={i} className="card skeleton-card">
                  <div className="skeleton skeleton-img" />
                  <div className="skeleton-body">
                    <div className="skeleton line short" />
                    <div className="skeleton line" />
                    <div className="skeleton line mid" />
                  </div>
                </div>
              ))}
            </div>
          )}
          {data && (
            <>
              <div className="results-head muted">
                {data.total} product{data.total === 1 ? '' : 's'} found{filters.q && ` for "${filters.q}"`}
              </div>
              {data.items.length === 0 ? (
                <EmptyState title="No products found">
                  <p className="muted">Try changing your search or filters.</p>
                </EmptyState>
              ) : (
                <div className="product-grid">
                  {data.items.map((p, i) => (
                    <ProductCard key={p.id} index={i} product={p} adding={adding === p.id} onAdd={user && user.role !== 'customer' ? null : handleAdd} />
                  ))}
                </div>
              )}
              {data.pages > 1 && (
                <div className="pagination">
                  <button className="btn btn-ghost" disabled={filters.page <= 1} onClick={() => update({ page: filters.page - 1 })}>
                    Previous
                  </button>
                  <span>
                    Page {data.page} of {data.pages}
                  </span>
                  <button className="btn btn-ghost" disabled={filters.page >= data.pages} onClick={() => update({ page: filters.page + 1 })}>
                    Next
                  </button>
                </div>
              )}
            </>
          )}
        </section>
      </div>
    </div>
  )
}

function PriceFilter({ min, max, onApply }) {
  const [lo, setLo] = useState(min)
  const [hi, setHi] = useState(max)
  return (
    <form
      className="price-filter"
      onSubmit={(e) => {
        e.preventDefault()
        onApply({ min_price: lo, max_price: hi })
      }}
    >
      <span className="label-text">Price (₹)</span>
      <div className="row">
        <input type="number" min="0" placeholder="Min" value={lo} onChange={(e) => setLo(e.target.value)} />
        <input type="number" min="0" placeholder="Max" value={hi} onChange={(e) => setHi(e.target.value)} />
      </div>
      <button className="btn btn-ghost btn-sm" type="submit">
        Apply
      </button>
    </form>
  )
}
