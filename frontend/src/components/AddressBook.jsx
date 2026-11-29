import { useEffect, useState } from 'react'
import { api } from '../api/client'
import { useToast } from '../context/ToastContext'
import { formatAddress, INDIAN_STATES } from '../utils/format'
import Loader from './Loader'

const BLANK = { label: 'Home', full_name: '', phone: '', address_line: '', city: '', state: '', pincode: '', is_default: false }
const MAX_ADDRESSES = 10

function AddressForm({ initial, onSubmit, onCancel }) {
  const [form, setForm] = useState(initial)
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')
  const set = (k) => (e) => setForm({ ...form, [k]: e.target.type === 'checkbox' ? e.target.checked : e.target.value })

  const submit = async (e) => {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await onSubmit(form)
    } catch (err) {
      setError(err.message)
      setBusy(false)
    }
  }

  return (
    <form className="address-form" onSubmit={submit} onInvalidCapture={() => setError('')}>
      {error && <div className="alert alert-error">{error}</div>}
      <div className="row">
        <label>
          Label
          <select value={form.label} onChange={set('label')}>
            {['Home', 'Work', 'Other'].map((l) => (
              <option key={l}>{l}</option>
            ))}
          </select>
        </label>
        <label>
          Full name
          <input required minLength={2} maxLength={120} value={form.full_name} onChange={set('full_name')} />
        </label>
        <label>
          Mobile number
          <input type="tel" required pattern="[6-9][0-9]{9}" maxLength={10} title="10 digit Indian mobile number" value={form.phone} onChange={set('phone')} />
        </label>
      </div>
      <label>
        Address
        <input required minLength={5} maxLength={255} placeholder="House no, street, area" value={form.address_line} onChange={set('address_line')} />
      </label>
      <div className="row three">
        <label>
          City
          <input required minLength={2} maxLength={80} value={form.city} onChange={set('city')} />
        </label>
        <label>
          State
          <select required value={form.state} onChange={set('state')}>
            <option value="">Select state</option>
            {INDIAN_STATES.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <label>
          PIN code
          <input required pattern="[0-9]{6}" maxLength={6} title="6 digit PIN code" value={form.pincode} onChange={set('pincode')} />
        </label>
      </div>
      <label className="checkbox">
        <input type="checkbox" checked={form.is_default} onChange={set('is_default')} /> Make this my default address
      </label>
      <div className="row-actions">
        <button className="btn btn-primary" disabled={busy}>
          {busy ? 'Saving...' : 'Save address'}
        </button>
        <button type="button" className="btn btn-ghost" onClick={onCancel} disabled={busy}>
          Cancel
        </button>
      </div>
    </form>
  )
}

export default function AddressBook() {
  const toast = useToast()
  const [list, setList] = useState(null)
  const [editing, setEditing] = useState(null) // null | 'new' | address id

  const load = () =>
    api
      .addresses()
      .then(setList)
      .catch((e) => {
        toast.error(e.message)
        setList([])
      })

  useEffect(() => {
    load()
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [])

  const save = async (form) => {
    if (editing === 'new') await api.createAddress(form)
    else await api.updateAddress(editing, form)
    toast.success('Address saved')
    setEditing(null)
    await load()
  }

  const makeDefault = async (id) => {
    try {
      setList(await api.setDefaultAddress(id))
      toast.success('Default address updated')
    } catch (e) {
      toast.error(e.message)
    }
  }

  const remove = async (id) => {
    if (!window.confirm('Delete this address?')) return
    try {
      await api.deleteAddress(id)
      toast.success('Address deleted')
      await load()
    } catch (e) {
      toast.error(e.message)
    }
  }

  return (
    <section className="card address-book">
      <div className="page-head">
        <h3>Saved addresses</h3>
        {editing === null && list && list.length < MAX_ADDRESSES && (
          <button className="btn btn-ghost btn-sm" onClick={() => setEditing('new')}>
            + Add address
          </button>
        )}
      </div>
      {!list ? (
        <Loader />
      ) : (
        <>
          {editing === 'new' && <AddressForm initial={{ ...BLANK, is_default: list.length === 0 }} onSubmit={save} onCancel={() => setEditing(null)} />}
          {list.length === 0 && editing === null && <p className="muted">No saved addresses yet. Add one for faster checkout.</p>}
          <div className="address-grid">
            {list.map((a) =>
              editing === a.id ? (
                <div className="address-card editing" key={a.id}>
                  <AddressForm initial={{ ...BLANK, ...a }} onSubmit={save} onCancel={() => setEditing(null)} />
                </div>
              ) : (
                <div className={`address-card${a.is_default ? ' default' : ''}`} key={a.id}>
                  <div className="row">
                    <span className="badge">{a.label}</span>
                    {a.is_default && <span className="badge badge-active">Default</span>}
                  </div>
                  <strong>{a.full_name}</strong>
                  <span className="small">{formatAddress(a)}</span>
                  <span className="muted small">Phone: {a.phone}</span>
                  <div className="row-actions">
                    <button className="link-btn small" onClick={() => setEditing(a.id)} disabled={editing !== null}>
                      Edit
                    </button>
                    {!a.is_default && (
                      <button className="link-btn small" onClick={() => makeDefault(a.id)} disabled={editing !== null}>
                        Set as default
                      </button>
                    )}
                    <button className="link-btn danger small" onClick={() => remove(a.id)} disabled={editing !== null}>
                      Delete
                    </button>
                  </div>
                </div>
              ),
            )}
          </div>
        </>
      )}
    </section>
  )
}
