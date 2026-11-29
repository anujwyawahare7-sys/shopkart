import { useEffect, useState } from 'react'
import { api } from '../../api/client'
import Loader, { EmptyState } from '../../components/Loader'
import { useToast } from '../../context/ToastContext'
import { formatDay, formatINR } from '../../utils/format'

const BLANK = {
  code: '',
  description: '',
  discount_type: 'percent',
  value: '',
  max_discount: '',
  min_order_amount: '',
  expires_on: '',
  usage_limit: '',
  per_user_limit: '1',
}

const todayISO = () => {
  const d = new Date()
  return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
}

function couponState(c) {
  if (!c.is_active) return { label: 'Disabled', cls: 'badge-inactive' }
  if (c.expires_at && new Date(c.expires_at).getTime() <= Date.now()) return { label: 'Expired', cls: 'badge-cancelled' }
  if (c.usage_limit != null && c.used_count >= c.usage_limit) return { label: 'Used up', cls: 'badge-cancelled' }
  return { label: 'Live', cls: 'badge-active' }
}

export default function AdminCoupons() {
  const toast = useToast()
  const [list, setList] = useState(null)
  const [form, setForm] = useState(BLANK)
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState('')
  const [busyId, setBusyId] = useState(null)

  useEffect(() => {
    api
      .adminCoupons()
      .then(setList)
      .catch((e) => {
        toast.error(e.message)
        setList([])
      })
  }, [toast])

  const set = (k) => (e) => setForm({ ...form, [k]: k === 'code' ? e.target.value.toUpperCase() : e.target.value })

  const create = async (e) => {
    e.preventDefault()
    setError('')
    setSaving(true)
    const num = (v) => (v === '' ? null : Number(v))
    try {
      const created = await api.adminCreateCoupon({
        code: form.code.trim(),
        description: form.description.trim() || null,
        discount_type: form.discount_type,
        value: Number(form.value),
        max_discount: form.discount_type === 'percent' ? num(form.max_discount) : null,
        min_order_amount: num(form.min_order_amount) ?? 0,
        expires_on: form.expires_on || null,
        usage_limit: num(form.usage_limit),
        per_user_limit: Number(form.per_user_limit) || 1,
      })
      setList((l) => [created, ...l])
      setForm(BLANK)
      toast.success(`Coupon ${created.code} created`)
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  const toggle = async (c) => {
    setBusyId(c.id)
    try {
      const updated = await api.adminUpdateCoupon(c.id, { is_active: !c.is_active })
      setList((l) => l.map((x) => (x.id === updated.id ? updated : x)))
      toast.success(`${updated.code} ${updated.is_active ? 'enabled' : 'disabled'}`)
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const percent = form.discount_type === 'percent'

  return (
    <div>
      <h1>Coupons</h1>
      <div className="admin-grid">
        <div className="card">
          <h3>All coupons</h3>
          {!list ? (
            <Loader />
          ) : list.length === 0 ? (
            <EmptyState title="No coupons yet" />
          ) : (
            <div className="table-wrap">
              <table className="table">
                <thead>
                  <tr>
                    <th>Code</th>
                    <th>Offer</th>
                    <th className="right">Used</th>
                    <th>Status</th>
                    <th className="right">Action</th>
                  </tr>
                </thead>
                <tbody>
                  {list.map((c) => {
                    const st = couponState(c)
                    return (
                      <tr key={c.id} className={c.is_active ? '' : 'inactive'}>
                        <td>
                          <code>{c.code}</code>
                          {c.description && <div className="muted small">{c.description}</div>}
                        </td>
                        <td className="small">
                          {c.discount_type === 'percent' ? `${Number(c.value)}%` : formatINR(c.value)} off
                          {c.max_discount ? ` · max ${formatINR(c.max_discount)}` : ''}
                          {Number(c.min_order_amount) > 0 ? ` · min ${formatINR(c.min_order_amount)}` : ''}
                          <div className="muted">
                            {c.per_user_limit}/customer{c.expires_at ? ` · till ${formatDay(c.expires_at)}` : ''}
                          </div>
                        </td>
                        <td className="right">
                          {c.used_count}
                          {c.usage_limit != null ? ` / ${c.usage_limit}` : ''}
                        </td>
                        <td>
                          <span className={`badge ${st.cls}`}>{st.label}</span>
                        </td>
                        <td className="right">
                          <button className={`link-btn${c.is_active ? ' danger' : ''}`} disabled={busyId === c.id} onClick={() => toggle(c)}>
                            {c.is_active ? 'Disable' : 'Enable'}
                          </button>
                        </td>
                      </tr>
                    )
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        <form className="card" onSubmit={create} onInvalidCapture={() => setError('')}>
          <h3>Create coupon</h3>
          {error && <div className="alert alert-error">{error}</div>}
          <label>
            Code
            <input required pattern="[A-Za-z0-9]{3,20}" title="3-20 letters or digits" maxLength={20} placeholder="e.g. DIWALI20" value={form.code} onChange={set('code')} />
          </label>
          <label>
            Description (shown to customers)
            <input maxLength={200} value={form.description} onChange={set('description')} placeholder="e.g. Festive sale: 20% off" />
          </label>
          <div className="grid-2">
            <label>
              Type
              <select value={form.discount_type} onChange={set('discount_type')}>
                <option value="percent">Percentage</option>
                <option value="flat">Flat amount (₹)</option>
              </select>
            </label>
            <label>
              {percent ? 'Discount (%)' : 'Discount (₹)'}
              <input required type="number" min="1" max={percent ? 90 : undefined} step={percent ? '1' : '0.01'} value={form.value} onChange={set('value')} />
            </label>
            {percent && (
              <label>
                Max discount (₹)
                <input type="number" min="1" step="0.01" placeholder="No cap" value={form.max_discount} onChange={set('max_discount')} />
              </label>
            )}
            <label>
              Min order (₹)
              <input type="number" min="0" step="0.01" placeholder="0" value={form.min_order_amount} onChange={set('min_order_amount')} />
            </label>
            <label>
              Expires on
              <input type="date" min={todayISO()} value={form.expires_on} onChange={set('expires_on')} />
            </label>
            <label>
              Total uses
              <input type="number" min="1" step="1" placeholder="Unlimited" value={form.usage_limit} onChange={set('usage_limit')} />
            </label>
            <label>
              Uses per customer
              <input required type="number" min="1" max="100" step="1" value={form.per_user_limit} onChange={set('per_user_limit')} />
            </label>
          </div>
          <button className="btn btn-primary btn-block" disabled={saving}>
            {saving ? 'Creating...' : 'Create coupon'}
          </button>
        </form>
      </div>
    </div>
  )
}
