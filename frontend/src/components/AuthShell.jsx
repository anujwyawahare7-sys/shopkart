import RotatingWord from './RotatingWord'

const TAGLINES = ['shop smarter', 'sell faster', 'pay with UPI', 'track every order']
const INNER_CHIPS = ['UPI', 'Cards', 'COD']
const OUTER_CHIPS = ['Wallet', 'Coupons', 'Returns', 'Reviews']
const PERKS = ['₹10,000 demo wallet', 'Verified sellers', '7-day returns', 'Secure payments']

function CartIcon({ size = 40 }) {
  return (
    <svg width={size} height={size} viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
      <circle cx="9" cy="21" r="1" />
      <circle cx="20" cy="21" r="1" />
      <path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6" />
    </svg>
  )
}

function Orbit({ className, chips }) {
  return (
    <div className={`orbit ${className}`}>
      {chips.map((chip, i) => (
        <span key={chip} className="orbit-item" style={{ '--a': `${(360 / chips.length) * i}deg` }}>
          <span className="orbit-chip">{chip}</span>
        </span>
      ))}
    </div>
  )
}

const onMove = (e) => {
  const r = e.currentTarget.getBoundingClientRect()
  e.currentTarget.style.setProperty('--mx', `${e.clientX - r.left}px`)
  e.currentTarget.style.setProperty('--my', `${e.clientY - r.top}px`)
}

/** Split layout for login / signup: animated brand showcase beside the form. */
export default function AuthShell({ children }) {
  return (
    <div className="auth-page auth-split">
      <aside className="auth-showcase" aria-hidden="true" onPointerMove={onMove}>
        <span className="orb auth-orb-1" />
        <span className="orb auth-orb-2" />
        <span className="orb auth-orb-3" />
        <div className="auth-brand">
          <span className="auth-brand-mark">
            <CartIcon size={18} />
          </span>
          ShopKart
        </div>
        <h2 className="auth-tagline">
          One account to
          <br />
          <RotatingWord words={TAGLINES} interval={2400} />
        </h2>
        <div className="auth-scene">
          <span className="pulse-ring" />
          <span className="pulse-ring" />
          <span className="pulse-ring" />
          <Orbit className="orbit-inner" chips={INNER_CHIPS} />
          <Orbit className="orbit-outer" chips={OUTER_CHIPS} />
          <div className="auth-logo">
            <CartIcon />
          </div>
        </div>
        <div className="float-card float-card-1">
          <span className="float-icon success">✓</span>
          <span>
            <strong>Order placed</strong>
            <span className="float-sub">₹1,299 · paid via UPI</span>
          </span>
        </div>
        <div className="float-card float-card-2">
          <span className="float-icon">
            <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <rect x="1" y="3" width="15" height="13" />
              <path d="M16 8h4l3 3v5h-7V8z" />
              <circle cx="5.5" cy="18.5" r="2.5" />
              <circle cx="18.5" cy="18.5" r="2.5" />
            </svg>
          </span>
          <span>
            <strong>Out for delivery</strong>
            <span className="float-progress">
              <span />
            </span>
          </span>
        </div>
        <ul className="auth-perks">
          {PERKS.map((perk, i) => (
            <li key={perk} style={{ '--i': i }}>
              {perk}
            </li>
          ))}
        </ul>
      </aside>
      {children}
    </div>
  )
}
