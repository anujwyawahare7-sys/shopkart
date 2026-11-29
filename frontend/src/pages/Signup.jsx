import { useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import AuthShell from '../components/AuthShell'
import { useAuth } from '../context/AuthContext'
import { homePath } from '../utils/format'
import { RoleTabs } from './Login'

export default function Signup() {
  const { signup } = useAuth()
  const navigate = useNavigate()
  const [role, setRole] = useState('customer')
  const [form, setForm] = useState({ full_name: '', email: '', phone: '', store_name: '', password: '', confirm: '' })
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    if (form.password !== form.confirm) {
      setError('Passwords do not match')
      return
    }
    setBusy(true)
    try {
      const user = await signup({
        full_name: form.full_name.trim(),
        email: form.email.trim(),
        phone: form.phone.trim() || null,
        store_name: role === 'seller' ? form.store_name.trim() : null,
        password: form.password,
        role,
      })
      navigate(homePath(user.role), { replace: true })
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AuthShell>
      <form className="card auth-card" onSubmit={submit} onInvalidCapture={() => setError('')}>
        <h1>Create your account</h1>
        <p className="muted">
          {role === 'customer' ? 'Customers get ₹10,000 demo money in their wallet on signup!' : 'Open your store and start selling across India.'}
        </p>
        <RoleTabs role={role} setRole={setRole} />
        {error && <div className="alert alert-error">{error}</div>}
        <label>
          Full name
          <input required minLength={2} maxLength={120} autoComplete="name" value={form.full_name} onChange={set('full_name')} />
        </label>
        {role === 'seller' && (
          <label>
            Store name
            <input required maxLength={120} value={form.store_name} onChange={set('store_name')} />
          </label>
        )}
        <label>
          Email
          <input type="email" required autoComplete="email" value={form.email} onChange={set('email')} />
        </label>
        <label>
          Mobile number <span className="muted small">(optional)</span>
          <input type="tel" pattern="[6-9][0-9]{9}" title="10 digit Indian mobile number" maxLength={10} value={form.phone} onChange={set('phone')} />
        </label>
        <div className="row">
          <label>
            Password
            <input type="password" required minLength={8} maxLength={72} autoComplete="new-password" value={form.password} onChange={set('password')} />
          </label>
          <label>
            Confirm password
            <input type="password" required minLength={8} maxLength={72} autoComplete="new-password" value={form.confirm} onChange={set('confirm')} />
          </label>
        </div>
        <button className="btn btn-primary btn-block" disabled={busy}>
          {busy ? 'Creating account...' : `Sign up as ${role}`}
        </button>
        <p className="muted center">
          Already have an account? <Link to="/login">Log in</Link>
        </p>
      </form>
    </AuthShell>
  )
}
