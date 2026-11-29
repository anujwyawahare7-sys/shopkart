import { useEffect, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { EmptyState } from '../components/Loader'
import { refreshNotifications } from '../components/NotificationBell'
import PaymentOptions, { initialPayment, toPaymentPayload, usePaymentProcessor } from '../components/PaymentOptions'
import ProductImage from '../components/ProductImage'
import { useAuth } from '../context/AuthContext'
import { useCart } from '../context/CartContext'
import { useToast } from '../context/ToastContext'
import { formatAddress, formatDay, formatINR } from '../utils/format'

function defaultAddress(user) {
  return [user.address_line, user.city, user.state, user.pincode].filter(Boolean).join(', ')
}

function offerText(c) {
  const off = c.discount_type === 'percent' ? `${Number(c.value)}% off` : `${formatINR(c.value)} off`
  const cap = c.max_discount ? ` up to ${formatINR(c.max_discount)}` : ''
  const min = Number(c.min_order_amount) > 0 ? ` on orders above ${formatINR(c.min_order_amount)}` : ''
  return `${off}${cap}${min}`
}

export default function Cart() {
  const { user, refreshUser } = useAuth()
  const { cart, setCart, refresh } = useCart()
  const toast = useToast()
  const navigate = useNavigate()
  const [busyId, setBusyId] = useState(null)
  const [placing, setPlacing] = useState(false)
  const [error, setError] = useState('')
  const [payment, setPayment] = useState(() => initialPayment('upi'))
  const { runPayment, overlay } = usePaymentProcessor()
  const [shipping, setShipping] = useState({
    shipping_name: user.full_name,
    shipping_phone: user.phone || '',
    shipping_address: defaultAddress(user),
  })
  const [addresses, setAddresses] = useState([])
  const [addressId, setAddressId] = useState('')
  const [offers, setOffers] = useState([])
  const [couponInput, setCouponInput] = useState('')
  const [coupon, setCoupon] = useState(null)
  const [couponError, setCouponError] = useState('')
  const [applying, setApplying] = useState(false)

  const pickAddress = (a) => {
    setAddressId(a ? String(a.id) : '')
    if (a) setShipping({ shipping_name: a.full_name, shipping_phone: a.phone, shipping_address: formatAddress(a) })
  }

  useEffect(() => {
    api
      .addresses()
      .then((list) => {
        setAddresses(list)
        const preferred = list.find((a) => a.is_default) || list[0]
        if (preferred) pickAddress(preferred)
      })
      .catch(() => {})
    api.coupons().then(setOffers).catch(() => {})
  }, [])

  // Re-validate an applied coupon whenever the cart changes.
  useEffect(() => {
    if (!coupon || cart.items.length === 0) return
    let active = true
    api
      .applyCoupon(coupon.code)
      .then((q) => active && setCoupon(q))
      .catch((e) => {
        if (!active) return
        setCoupon(null)
        setCouponError(`${coupon.code} was removed: ${e.message}`)
      })
    return () => {
      active = false
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [cart.total])

  const applyCoupon = async (code) => {
    const value = (code ?? couponInput).trim()
    if (!value) return
    setApplying(true)
    setCouponError('')
    try {
      const q = await api.applyCoupon(value)
      setCoupon(q)
      setCouponInput('')
      toast.success(`${q.code} applied. You save ${formatINR(q.discount)}!`)
    } catch (e) {
      setCouponError(e.message)
    } finally {
      setApplying(false)
    }
  }

  const removeCoupon = () => {
    setCoupon(null)
    setCouponError('')
  }

  const changeQty = async (item, quantity) => {
    setBusyId(item.id)
    try {
      setCart(await api.updateCartItem(item.id, quantity))
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const remove = async (item) => {
    setBusyId(item.id)
    try {
      setCart(await api.removeCartItem(item.id))
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const placeOrder = async (e) => {
    e.preventDefault()
    setError('')
    setPlacing(true)
    try {
      const order = await runPayment(payment, payable, () =>
        api.checkout({ ...shipping, payment: toPaymentPayload(payment), coupon_code: coupon?.code || null }),
      )
      toast.success(
        payment.method === 'cod' ? `Order #${order.id} placed! Pay on delivery.` : `Payment successful! Order #${order.id} placed.`,
      )
      await Promise.all([refresh(), refreshUser()])
      refreshNotifications()
      navigate(`/orders/${order.id}`)
    } catch (err) {
      setError(err.message)
      refresh()
    } finally {
      setPlacing(false)
    }
  }

  if (cart.items.length === 0) {
    return (
      <EmptyState title="Your cart is empty">
        <p className="muted">Looks like you haven't added anything yet.</p>
        <Link to="/" className="btn btn-primary">
          Start shopping
        </Link>
      </EmptyState>
    )
  }

  const balance = Number(user.wallet_balance)
  const discount = coupon ? Number(coupon.discount) : 0
  const payable = coupon ? Number(coupon.total) : Number(cart.total)
  const unavailable = cart.items.some((i) => !i.product.is_active || i.product.is_blocked || i.quantity > i.product.stock)
  const payLabel =
    payment.method === 'cod'
      ? `Place order · Pay ${formatINR(payable)} on delivery`
      : `Pay ${formatINR(payable)}${payment.method === 'wallet' ? ' from wallet' : ''}`

  return (
    <div>
      <h1>Shopping Cart</h1>
      <div className="cart-layout">
        <div className="card">
          {cart.items.map((item) => {
            const p = item.product
            const problem = !p.is_active || p.is_blocked
              ? 'No longer available'
              : p.stock === 0
                ? 'Out of stock'
                : item.quantity > p.stock
                  ? `Only ${p.stock} left in stock`
                  : null
            return (
              <div key={item.id} className="cart-item">
                <Link to={`/products/${p.id}`}>
                  <ProductImage src={p.image_url} name={p.name} className="thumb" />
                </Link>
                <div className="cart-item-info">
                  <Link to={`/products/${p.id}`} className="product-title">
                    {p.name}
                  </Link>
                  <div className="muted small">Sold by {p.seller_name}</div>
                  <div className="price">{formatINR(p.price)}</div>
                  {problem && <div className="text-error small">{problem}</div>}
                </div>
                <div className="cart-item-actions">
                  <div className="qty-stepper">
                    <button disabled={busyId === item.id || item.quantity <= 1} onClick={() => changeQty(item, item.quantity - 1)} aria-label="Decrease quantity">
                      −
                    </button>
                    <span>{item.quantity}</span>
                    <button disabled={busyId === item.id || item.quantity >= p.stock} onClick={() => changeQty(item, item.quantity + 1)} aria-label="Increase quantity">
                      +
                    </button>
                  </div>
                  <strong>{formatINR(item.subtotal)}</strong>
                  <button className="link-btn danger" disabled={busyId === item.id} onClick={() => remove(item)}>
                    Remove
                  </button>
                </div>
              </div>
            )
          })}
        </div>

        <form className="card checkout" onSubmit={placeOrder} onInvalidCapture={() => setError('')}>
          <h3>Order summary</h3>
          <div className="summary-row">
            <span>Items ({cart.item_count})</span>
            <span>{formatINR(cart.total)}</span>
          </div>
          <div className="summary-row">
            <span>Delivery</span>
            <span className="text-success">FREE</span>
          </div>
          {coupon && (
            <div className="summary-row text-success">
              <span>Coupon ({coupon.code})</span>
              <span>−{formatINR(discount)}</span>
            </div>
          )}
          <div className="summary-row total">
            <span>Total</span>
            <span>{formatINR(payable)}</span>
          </div>
          {coupon && <p className="text-success small">You save {formatINR(discount)} on this order</p>}

          <h3>Coupons &amp; offers</h3>
          {coupon ? (
            <div className="coupon-applied">
              <div>
                <strong>{coupon.code}</strong>
                <div className="muted small">{coupon.description || 'Coupon applied'}</div>
              </div>
              <button type="button" className="link-btn danger small" onClick={removeCoupon}>
                Remove
              </button>
            </div>
          ) : (
            <div className="coupon-row">
              <input
                aria-label="Coupon code"
                placeholder="Enter coupon code"
                maxLength={20}
                value={couponInput}
                onChange={(e) => setCouponInput(e.target.value.toUpperCase())}
                onKeyDown={(e) => {
                  if (e.key === 'Enter') {
                    e.preventDefault()
                    applyCoupon()
                  }
                }}
              />
              <button type="button" className="btn btn-ghost" disabled={applying || !couponInput.trim()} onClick={() => applyCoupon()}>
                Apply
              </button>
            </div>
          )}
          {couponError && <div className="text-error small coupon-error">{couponError}</div>}
          {!coupon && offers.length > 0 && (
            <div className="offers">
              {offers.map((o) => (
                <div className="offer" key={o.id}>
                  <div>
                    <code>{o.code}</code>
                    <div className="small">{o.description || offerText(o)}</div>
                    {o.expires_at && <div className="muted small">Valid till {formatDay(o.expires_at)}</div>}
                  </div>
                  <button type="button" className="link-btn small" disabled={applying} onClick={() => applyCoupon(o.code)}>
                    Apply
                  </button>
                </div>
              ))}
            </div>
          )}

          <h3>Delivery address</h3>
          {addresses.length > 0 && (
            <label>
              Saved addresses
              <select value={addressId} onChange={(e) => pickAddress(addresses.find((a) => String(a.id) === e.target.value))}>
                {addresses.map((a) => (
                  <option key={a.id} value={a.id}>
                    {a.label} · {a.full_name} · {a.city}
                    {a.is_default ? ' (default)' : ''}
                  </option>
                ))}
                <option value="">Enter a different address</option>
              </select>
            </label>
          )}
          <label>
            Full name
            <input required minLength={2} maxLength={120} value={shipping.shipping_name} onChange={(e) => { setAddressId(''); setShipping({ ...shipping, shipping_name: e.target.value }) }} />
          </label>
          <label>
            Mobile number
            <input required type="tel" pattern="[6-9][0-9]{9}" maxLength={10} title="10 digit Indian mobile number" value={shipping.shipping_phone} onChange={(e) => { setAddressId(''); setShipping({ ...shipping, shipping_phone: e.target.value }) }} />
          </label>
          <label>
            Address
            <textarea required minLength={10} maxLength={500} rows={3} placeholder="House no, street, city, state, PIN code" value={shipping.shipping_address} onChange={(e) => { setAddressId(''); setShipping({ ...shipping, shipping_address: e.target.value }) }} />
          </label>
          <p className="muted small">
            <Link to="/settings">Manage saved addresses</Link>
          </p>

          <h3>Payment method</h3>
          <PaymentOptions value={payment} onChange={setPayment} amount={payable} walletBalance={balance} />

          {error && <div className="alert alert-error">{error}</div>}
          {unavailable && <div className="alert alert-error">Some items in your cart are unavailable. Remove them or reduce the quantity to continue.</div>}
          <button className="btn btn-primary btn-block" disabled={placing || unavailable}>
            {placing ? 'Processing...' : payLabel}
          </button>
          <p className="muted small center">🔒 Demo store — payments are simulated and no real money is charged.</p>
        </form>
      </div>
      {overlay}
    </div>
  )
}
