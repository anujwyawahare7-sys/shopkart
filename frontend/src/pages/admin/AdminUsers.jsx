import { useCallback, useEffect, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { api } from '../../api/client'
import Loader, { EmptyState } from '../../components/Loader'
import { useToast } from '../../context/ToastContext'
import { formatDate, formatINR } from '../../utils/format'
import Pager from './Pager'

export default function AdminUsers() {
  const toast = useToast()
  const [params, setParams] = useSearchParams()
  const [data, setData] = useState(null)
  const [search, setSearch] = useState(params.get('q') || '')
  const [busyId, setBusyId] = useState(null)
  const [walletFor, setWalletFor] = useState(null)
  const [adjust, setAdjust] = useState({ type: 'credit', amount: '', reason: '' })

  const query = {
    q: params.get('q') || undefined,
    role: params.get('role') || undefined,
    status: params.get('status') || undefined,
    page: Number(params.get('page')) || 1,
  }
  const key = params.toString()

  const load = useCallback(() => {
    setData(null)
    api
      .adminUsers(query)
      .then(setData)
      .catch((e) => {
        toast.error(e.message)
        setData({ items: [], total: 0, page: 1, pages: 1 })
      })
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key, toast])

  useEffect(load, [load])

  const setFilter = (name, value) => {
    const next = new URLSearchParams(params)
    if (value) next.set(name, value)
    else next.delete(name)
    if (name !== 'page') next.delete('page')
    setParams(next)
  }

  const replace = (u) => setData((d) => ({ ...d, items: d.items.map((x) => (x.id === u.id ? u : x)) }))

  const toggleActive = async (u) => {
    const msg = u.is_active
      ? `Deactivate ${u.email}? They will be logged out and cannot sign in${u.role === 'seller' ? ', and all their products will be hidden from the store' : ''}.`
      : `Reactivate ${u.email}?${u.role === 'seller' ? ' Their products stay hidden until they re-publish them from My Products.' : ''}`
    if (!window.confirm(msg)) return
    setBusyId(u.id)
    try {
      replace(await api.adminUpdateUser(u.id, { is_active: !u.is_active }))
      toast.success(u.is_active ? 'User deactivated' : 'User reactivated')
    } catch (e) {
      toast.error(e.message)
    } finally {
      setBusyId(null)
    }
  }

  const submitAdjust = async (e, u) => {
    e.preventDefault()
    setBusyId(u.id)
    try {
      const updated = await api.adminAdjustWallet(u.id, { ...adjust, amount: Number(adjust.amount), reason: adjust.reason.trim() })
      replace(updated)
      toast.success(`${formatINR(adjust.amount)} ${adjust.type === 'credit' ? 'credited to' : 'debited from'} ${u.full_name}`)
      setWalletFor(null)
      setAdjust({ type: 'credit', amount: '', reason: '' })
    } catch (err) {
      toast.error(err.message)
    } finally {
      setBusyId(null)
    }
  }

  return (
    <div>
      <h1>Users</h1>
      <div className="toolbar">
        <form
          className="row"
          onSubmit={(e) => {
            e.preventDefault()
            setFilter('q', search.trim())
          }}
        >
          <input type="search" placeholder="Search name, email, phone, store" value={search} maxLength={100} onChange={(e) => setSearch(e.target.value)} />
          <button className="btn btn-ghost">Search</button>
        </form>
        <select value={params.get('role') || ''} onChange={(e) => setFilter('role', e.target.value)} aria-label="Role">
          <option value="">All roles</option>
          <option value="customer">Customers</option>
          <option value="seller">Sellers</option>
          <option value="admin">Admins</option>
        </select>
        <select value={params.get('status') || ''} onChange={(e) => setFilter('status', e.target.value)} aria-label="Status">
          <option value="">Any status</option>
          <option value="active">Active</option>
          <option value="inactive">Inactive</option>
        </select>
      </div>

      {!data ? (
        <Loader />
      ) : data.items.length === 0 ? (
        <EmptyState title="No users found" />
      ) : (
        <>
          <div className="card table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>User</th>
                  <th>Role</th>
                  <th>Phone</th>
                  <th className="right">Wallet</th>
                  <th>Joined</th>
                  <th>Status</th>
                  <th className="right">Actions</th>
                </tr>
              </thead>
              <tbody>
                {data.items.map((u) => (
                  <UserRow
                    key={u.id}
                    u={u}
                    busy={busyId === u.id}
                    walletOpen={walletFor === u.id}
                    onToggle={() => toggleActive(u)}
                    onWallet={() => setWalletFor(walletFor === u.id ? null : u.id)}
                    adjust={adjust}
                    setAdjust={setAdjust}
                    onSubmitAdjust={(e) => submitAdjust(e, u)}
                  />
                ))}
              </tbody>
            </table>
          </div>
          <Pager page={data.page} pages={data.pages} total={data.total} onChange={(p) => setFilter('page', String(p))} />
        </>
      )}
    </div>
  )
}

function UserRow({ u, busy, walletOpen, onToggle, onWallet, adjust, setAdjust, onSubmitAdjust }) {
  const isAdmin = u.role === 'admin'
  return (
    <>
      <tr className={u.is_active ? '' : 'inactive'}>
        <td>
          <strong>{u.full_name}</strong>
          {u.store_name && <span className="muted small"> · {u.store_name}</span>}
          <div className="muted small">{u.email}</div>
        </td>
        <td>
          <span className={`badge badge-role-${u.role}`}>{u.role}</span>
        </td>
        <td className="small">{u.phone || '—'}</td>
        <td className="right">{isAdmin ? '—' : formatINR(u.wallet_balance)}</td>
        <td className="muted small">{formatDate(u.created_at)}</td>
        <td>
          <span className={`badge ${u.is_active ? 'badge-active' : 'badge-inactive'}`}>{u.is_active ? 'Active' : 'Inactive'}</span>
        </td>
        <td className="right">
          {isAdmin ? (
            <span className="muted small">—</span>
          ) : (
            <div className="actions">
              <button className="link-btn" disabled={busy} onClick={onWallet}>
                {walletOpen ? 'Close' : 'Wallet'}
              </button>
              <button className={`link-btn ${u.is_active ? 'danger' : ''}`} disabled={busy} onClick={onToggle}>
                {u.is_active ? 'Deactivate' : 'Activate'}
              </button>
            </div>
          )}
        </td>
      </tr>
      {walletOpen && (
        <tr className="expanded">
          <td colSpan={7}>
            <form className="inline-form" onSubmit={onSubmitAdjust}>
              <label>
                Type
                <select value={adjust.type} onChange={(e) => setAdjust({ ...adjust, type: e.target.value })}>
                  <option value="credit">Credit (add)</option>
                  <option value="debit">Debit (deduct)</option>
                </select>
              </label>
              <label>
                Amount (₹)
                <input type="number" required min="1" max="100000" step="0.01" value={adjust.amount} onChange={(e) => setAdjust({ ...adjust, amount: e.target.value })} />
              </label>
              <label style={{ flex: 2 }}>
                Reason (shown to user)
                <input required minLength={3} maxLength={200} value={adjust.reason} onChange={(e) => setAdjust({ ...adjust, reason: e.target.value })} placeholder="e.g. Goodwill credit for delayed delivery" />
              </label>
              <button className="btn btn-primary btn-sm" disabled={busy}>
                Apply
              </button>
            </form>
          </td>
        </tr>
      )}
    </>
  )
}
