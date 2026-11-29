import { useState } from 'react'
import { Link, useLocation, useNavigate } from 'react-router-dom'
import AuthShell from '../components/AuthShell'
import { useAuth } from '../context/AuthContext'
import { postLoginPath } from '../utils/format'

export default function Login({ admin = false }) {
  const { login } = useAuth()
  const navigate = useNavigate()
  const location = useLocation()
  const [role, setRole] = useState('customer')
  const loginRole = admin ? 'admin' : role
  const [form, setForm] = useState({ email: '', password: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setBusy(true)
    try {
      const user = await login(form.email.trim(), form.password, loginRole)
      navigate(postLoginPath(user.role, location.state?.from), { replace: true })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthShell>
      <form className="card auth-card" onSubmit={submit} onInvalidCapture={() => setError('')}>
        <h1>{admin ? 'Admin login' : 'Welcome back'}</h1>
        <p className="muted">{admin ? 'Sign in to the ShopKart admin console' : 'Log in to continue to ShopKart'}</p>
        {!admin && <RoleTabs role={role} setRole={setRole} />}
        {admin && <div style={{ height: 12 }} />}
        {error && <div className="alert alert-error">{error}</div>}
        <label>
          Email
          <input type="email" required autoComplete="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} />
        </label>
        <label>
          Password
          <input type="password" required autoComplete="current-password" maxLength={72} value={form.password} onChange={(e) => setForm({ ...form, password: e.target.value })} />
        </label>
        <button className="btn btn-primary btn-block" disabled={busy}>
          {busy ? 'Logging in...' : admin ? 'Log in to admin console' : `Log in as ${role}`}
        </button>
        {admin ? (
          <p className="muted center">
            <Link to="/login">← Back to customer / seller login</Link>
          </p>
        ) : (
          <p className="muted center">
            New to ShopKart? <Link to="/signup">Create an account</Link>
          </p>
        )}
      </form>
    </AuthShell>
  )
}

export function RoleTabs({ role, setRole }) {
  return (
    <div className="role-tabs" role="tablist" data-role={role}>
      {[
        { value: 'customer', label: 'Customer', hint: 'Shop products' },
        { value: 'seller', label: 'Seller', hint: 'Sell products' },
      ].map((r) => (
        <button
          type="button"
          key={r.value}
          role="tab"
          aria-selected={role === r.value}
          className={role === r.value ? 'active' : ''}
          onClick={() => setRole(r.value)}
        >
          <strong>{r.label}</strong>
          <span className="small">{r.hint}</span>
        </button>
      ))}
    </div>
  )
}
