import { Link, Navigate, Route, Routes, useLocation } from 'react-router-dom'
import Navbar from './components/Navbar'
import ChatWidget from './components/ChatWidget'
import ProtectedRoute from './components/ProtectedRoute'
import Home from './pages/Home'
import ProductDetail from './pages/ProductDetail'
import Login from './pages/Login'
import Signup from './pages/Signup'
import Cart from './pages/Cart'
import Orders from './pages/Orders'
import OrderDetail from './pages/OrderDetail'
import Invoice from './pages/Invoice'
import Wishlist from './pages/Wishlist'
import Wallet from './pages/Wallet'
import Notifications from './pages/Notifications'
import Settings from './pages/Settings'
import NotFound from './pages/NotFound'
import SellerDashboard from './pages/seller/SellerDashboard'
import SellerProducts from './pages/seller/SellerProducts'
import ProductForm from './pages/seller/ProductForm'
import SellerOrders from './pages/seller/SellerOrders'
import SellerReturns from './pages/seller/SellerReturns'
import AdminDashboard from './pages/admin/AdminDashboard'
import AdminUsers from './pages/admin/AdminUsers'
import AdminProducts from './pages/admin/AdminProducts'
import AdminOrders from './pages/admin/AdminOrders'
import AdminCoupons from './pages/admin/AdminCoupons'
import { useAuth } from './context/AuthContext'
import { postLoginPath } from './utils/format'
import { openChat } from './utils/chat'

function GuestOnly({ children }) {
  const { user } = useAuth()
  const location = useLocation()
  if (user) return <Navigate to={postLoginPath(user.role, location.state?.from)} replace />
  return children
}

export default function App() {
  const { user } = useAuth()
  const isCustomer = user?.role === 'customer'
  return (
    <>
      <Navbar />
      <main className="container">
        <Routes>
          <Route path="/" element={<Home />} />
          <Route path="/products/:id" element={<ProductDetail />} />
          <Route path="/login" element={<GuestOnly><Login key="user" /></GuestOnly>} />
          <Route path="/signup" element={<GuestOnly><Signup /></GuestOnly>} />
          <Route path="/admin/login" element={<GuestOnly><Login key="admin" admin /></GuestOnly>} />

          <Route element={<ProtectedRoute roles={['customer']} />}>
            <Route path="/cart" element={<Cart />} />
            <Route path="/orders" element={<Orders />} />
            <Route path="/orders/:id" element={<OrderDetail />} />
            <Route path="/orders/:id/invoice" element={<Invoice />} />
            <Route path="/wishlist" element={<Wishlist />} />
          </Route>

          <Route element={<ProtectedRoute roles={['customer', 'seller']} />}>
            <Route path="/wallet" element={<Wallet />} />
          </Route>

          <Route element={<ProtectedRoute />}>
            <Route path="/notifications" element={<Notifications />} />
            <Route path="/settings" element={<Settings />} />
          </Route>

          <Route element={<ProtectedRoute roles={['seller']} />}>
            <Route path="/seller" element={<SellerDashboard />} />
            <Route path="/seller/products" element={<SellerProducts />} />
            <Route path="/seller/products/new" element={<ProductForm />} />
            <Route path="/seller/products/:id/edit" element={<ProductForm />} />
            <Route path="/seller/orders" element={<SellerOrders />} />
            <Route path="/seller/returns" element={<SellerReturns />} />
          </Route>

          <Route element={<ProtectedRoute roles={['admin']} />}>
            <Route path="/admin" element={<AdminDashboard />} />
            <Route path="/admin/users" element={<AdminUsers />} />
            <Route path="/admin/products" element={<AdminProducts />} />
            <Route path="/admin/orders" element={<AdminOrders />} />
            <Route path="/admin/coupons" element={<AdminCoupons />} />
          </Route>

          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
      <footer className="footer">
        <div className="container footer-grid">
          <div className="footer-brand">
            <Link to="/" className="brand">
              <img src="/favicon.svg" alt="" width="28" height="28" />
              <span className="brand-text">ShopKart</span>
            </Link>
            <p>Shop the best of India from trusted sellers – free delivery, easy 7-day returns and secure payments.</p>
            {user?.role !== 'admin' && (
              <button type="button" className="footer-chat" onClick={() => openChat()}>
                <span aria-hidden="true">✦</span> Chat with Kira, our shopping assistant
              </button>
            )}
          </div>
          <nav className="footer-col" aria-label="Shop">
            <h4>Shop</h4>
            <Link to="/">All products</Link>
            <Link to="/?category=Electronics">Electronics</Link>
            <Link to="/?category=Fashion">Fashion</Link>
            <Link to="/?category=Home+%26+Kitchen">Home &amp; Kitchen</Link>
          </nav>
          <nav className="footer-col" aria-label="Account">
            <h4>Your account</h4>
            {isCustomer ? (
              <>
                <Link to="/orders">Track orders</Link>
                <Link to="/wishlist">Wishlist</Link>
                <Link to="/wallet">Wallet</Link>
              </>
            ) : user ? (
              <>
                <Link to="/notifications">Notifications</Link>
                <Link to="/settings">Settings</Link>
              </>
            ) : (
              <>
                <Link to="/login">Log in</Link>
                <Link to="/signup">Create account</Link>
                <Link to="/signup">Become a seller</Link>
              </>
            )}
          </nav>
          <div className="footer-col">
            <h4>Why ShopKart</h4>
            <span>Free delivery across India</span>
            <span>UPI, cards, net banking &amp; COD</span>
            <span>7-day easy returns</span>
          </div>
        </div>
        <div className="container footer-bottom">
          © {new Date().getFullYear()} ShopKart · Prices in Indian Rupees (₹) · Demo payments only · <Link to="/admin/login">Admin</Link>
        </div>
      </footer>
      <ChatWidget />
    </>
  )
}
