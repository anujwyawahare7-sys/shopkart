import { useEffect, useRef, useState } from 'react'
import { Link, NavLink, useNavigate } from 'react-router-dom'
import { useAuth } from '../context/AuthContext'
import { useCart } from '../context/CartContext'
import { formatINR, homePath } from '../utils/format'
import NotificationBell from './NotificationBell'

export default function Navbar() {
  const { user, logout } = useAuth()
  const { cart } = useCart()
  const navigate = useNavigate()
  const [menuOpen, setMenuOpen] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const menuRef = useRef(null)

  useEffect(() => {
    const onClick = (e) => {
      if (menuRef.current && !menuRef.current.contains(e.target)) setMenuOpen(false)
    }
    const onKey = (e) => {
      if (e.key === 'Escape') {
        setMenuOpen(false)
        setMobileOpen(false)
      }
    }
    document.addEventListener('mousedown', onClick)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onClick)
      document.removeEventListener('keydown', onKey)
    }
  }, [])

  const handleLogout = () => {
    const wasAdmin = user?.role === 'admin'
    logout()
    setMenuOpen(false)
    navigate(wasAdmin ? '/admin/login' : '/login')
  }

  const isSeller = user?.role === 'seller'
  const isAdmin = user?.role === 'admin'
  const close = () => setMobileOpen(false)

  return (
    <header className="navbar">
      <div className="container navbar-inner">
        <Link to={homePath(user?.role)} className="brand" onClick={close}>
          <img src="/favicon.svg" alt="" width="28" height="28" />
          <span className="brand-text">ShopKart</span>{isSeller && <span className="brand-tag">Seller</span>}
          {isAdmin && <span className="brand-tag admin">Admin</span>}
        </Link>

        <button className="icon-btn hamburger" aria-label="Toggle menu" aria-expanded={mobileOpen} onClick={() => setMobileOpen((o) => !o)}>
          ☰
        </button>

        <nav className={`nav-links ${mobileOpen ? 'open' : ''}`}>
          {isAdmin ? (
            <>
              <NavLink to="/admin" end onClick={close}>
                Dashboard
              </NavLink>
              <NavLink to="/admin/users" onClick={close}>
                Users
              </NavLink>
              <NavLink to="/admin/products" onClick={close}>
                Products
              </NavLink>
              <NavLink to="/admin/orders" onClick={close}>
                Orders
              </NavLink>
              <NavLink to="/admin/coupons" onClick={close}>
                Coupons
              </NavLink>
              <NavLink to="/" end onClick={close}>
                View store
              </NavLink>
            </>
          ) : (
            <NavLink to="/" end onClick={close}>
              Shop
            </NavLink>
          )}
          {isSeller && (
            <>
              <NavLink to="/seller" end onClick={close}>
                Dashboard
              </NavLink>
              <NavLink to="/seller/products" onClick={close}>
                My Products
              </NavLink>
              <NavLink to="/seller/orders" onClick={close}>
                Orders
              </NavLink>
              <NavLink to="/seller/returns" onClick={close}>
                Returns
              </NavLink>
            </>
          )}
          {user?.role === 'customer' && (
            <>
              <NavLink to="/orders" onClick={close}>
                My Orders
              </NavLink>
              <NavLink to="/wishlist" onClick={close}>
                Wishlist
              </NavLink>
            </>
          )}
        </nav>

        <div className="nav-actions">
          {user ? (
            <>
              {!isAdmin && (
                <Link to="/wallet" className="wallet-chip" title="Wallet balance">
                  {formatINR(user.wallet_balance)}
                </Link>
              )}
              {user.role === 'customer' && (
                <Link to="/cart" className="icon-btn cart-btn" aria-label={`Cart (${cart.item_count} items)`}>
                  <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
                    <circle cx="9" cy="21" r="1" />
                    <circle cx="20" cy="21" r="1" />
                    <path d="M1 1h4l2.68 13.39a2 2 0 0 0 2 1.61h9.72a2 2 0 0 0 2-1.61L23 6H6" />
                  </svg>
                  {cart.item_count > 0 && <span className="count-badge">{cart.item_count}</span>}
                </Link>
              )}
              <NotificationBell />
              <div className="user-menu" ref={menuRef}>
                <button className="avatar" onClick={() => setMenuOpen((o) => !o)} aria-label="Account menu">
                  {user.full_name.charAt(0).toUpperCase()}
                </button>
                {menuOpen && (
                  <div className="dropdown">
                    <div className="dropdown-head">
                      <div>
                        <strong>{user.full_name}</strong>
                        <div className="muted small">{user.email}</div>
                      </div>
                    </div>
                    <Link to="/settings" onClick={() => setMenuOpen(false)}>
                      Settings
                    </Link>
                    {!isAdmin && (
                      <Link to="/wallet" onClick={() => setMenuOpen(false)}>
                        Wallet
                      </Link>
                    )}
                    <Link to="/notifications" onClick={() => setMenuOpen(false)}>
                      Notifications
                    </Link>
                    <button onClick={handleLogout}>Log out</button>
                  </div>
                )}
              </div>
            </>
          ) : (
            <>
              <Link to="/login" className="btn btn-ghost">
                Log in
              </Link>
              <Link to="/signup" className="btn btn-primary">
                Sign up
              </Link>
            </>
          )}
        </div>
      </div>
    </header>
  )
}
