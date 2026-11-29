import { useState } from 'react'
import { api } from '../api/client'
import AddressBook from '../components/AddressBook'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { formatDate, INDIAN_STATES as STATES } from '../utils/format'

export default function Settings() {
  const { user, setUser } = useAuth()
  const toast = useToast()
  const [profile, setProfile] = useState({
    full_name: user.full_name || '',
    phone: user.phone || '',
    store_name: user.store_name || '',
    address_line: user.address_line || '',
    city: user.city || '',
    state: user.state || '',
    pincode: user.pincode || '',
  })
  const [pw, setPw] = useState({ current_password: '', new_password: '', confirm: '' })
  const [saving, setSaving] = useState(false)
  const [changing, setChanging] = useState(false)
  const [profileError, setProfileError] = useState('')
  const [pwError, setPwError] = useState('')

  const set = (k) => (e) => setProfile({ ...profile, [k]: e.target.value })

  const saveProfile = async (e) => {
    e.preventDefault()
    setProfileError('')
    setSaving(true)
    try {
      const body = { ...profile }
      if (user.role !== 'seller') delete body.store_name
      Object.keys(body).forEach((k) => {
        body[k] = body[k].trim() || null
      })
      setUser(await api.updateMe(body))
      toast.success('Profile updated')
    } catch (err) {
      setProfileError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const changePassword = async (e) => {
    e.preventDefault()
    setPwError('')
    if (pw.new_password !== pw.confirm) {
      setPwError('New passwords do not match')
      return
    }
    setChanging(true)
    try {
      await api.changePassword({ current_password: pw.current_password, new_password: pw.new_password })
      setPw({ current_password: '', new_password: '', confirm: '' })
      toast.success('Password changed successfully')
    } catch (err) {
      setPwError(err.message)
    } finally {
      setChanging(false)
    }
  }

  return (
    <div>
      <h1>Settings</h1>
      <div className="settings-layout">
        <form className="card" onSubmit={saveProfile} onInvalidCapture={() => setProfileError('')}>
          <h3>Profile</h3>
          <div className="muted small">
            {user.email} · {user.role === 'seller' ? 'Seller account' : user.role === 'admin' ? 'Administrator' : 'Customer account'} · Member since {formatDate(user.created_at)}
          </div>
          {profileError && <div className="alert alert-error">{profileError}</div>}
          <div className="row">
            <label>
              Full name
              <input required minLength={2} maxLength={120} value={profile.full_name} onChange={set('full_name')} />
            </label>
            <label>
              Mobile number
              <input type="tel" pattern="[6-9][0-9]{9}" maxLength={10} title="10 digit Indian mobile number" value={profile.phone} onChange={set('phone')} />
            </label>
          </div>
          {user.role === 'seller' && (
            <label>
              Store name
              <input required maxLength={120} value={profile.store_name} onChange={set('store_name')} />
            </label>
          )}
          <label>
            Address
            <input maxLength={255} placeholder="House no, street, area" value={profile.address_line} onChange={set('address_line')} />
          </label>
          <div className="row three">
            <label>
              City
              <input maxLength={80} value={profile.city} onChange={set('city')} />
            </label>
            <label>
              State
              <select value={profile.state} onChange={set('state')}>
                <option value="">Select state</option>
                {STATES.map((s) => (
                  <option key={s} value={s}>
                    {s}
                  </option>
                ))}
              </select>
            </label>
            <label>
              PIN code
              <input pattern="[0-9]{6}" maxLength={6} title="6 digit PIN code" value={profile.pincode} onChange={set('pincode')} />
            </label>
          </div>
          <button className="btn btn-primary" disabled={saving}>
            {saving ? 'Saving...' : 'Save changes'}
          </button>
        </form>

        <form className="card" onSubmit={changePassword} onInvalidCapture={() => setPwError('')}>
          <h3>Change password</h3>
          {pwError && <div className="alert alert-error">{pwError}</div>}
          <label>
            Current password
            <input type="password" required autoComplete="current-password" maxLength={72} value={pw.current_password} onChange={(e) => setPw({ ...pw, current_password: e.target.value })} />
          </label>
          <label>
            New password
            <input type="password" required minLength={8} maxLength={72} autoComplete="new-password" value={pw.new_password} onChange={(e) => setPw({ ...pw, new_password: e.target.value })} />
          </label>
          <label>
            Confirm new password
            <input type="password" required minLength={8} maxLength={72} autoComplete="new-password" value={pw.confirm} onChange={(e) => setPw({ ...pw, confirm: e.target.value })} />
          </label>
          <button className="btn btn-primary" disabled={changing}>
            {changing ? 'Updating...' : 'Update password'}
          </button>
        </form>
      </div>
      {user.role === 'customer' && <AddressBook />}
    </div>
  )
}
