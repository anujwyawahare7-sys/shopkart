import { useCallback, useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import Loader, { EmptyState } from '../components/Loader'
import { refreshNotifications } from '../components/NotificationBell'
import { formatDate } from '../utils/format'

const PAGE = 20

export default function Notifications() {
  const navigate = useNavigate()
  const [items, setItems] = useState(null)
  const [unreadOnly, setUnreadOnly] = useState(false)
  const [hasMore, setHasMore] = useState(false)

  const load = useCallback(
    async (offset = 0) => {
      const page = await api.notifications({ limit: PAGE, offset, unread_only: unreadOnly || undefined })
      setItems((prev) => (offset === 0 ? page : [...(prev || []), ...page]))
      setHasMore(page.length === PAGE)
    },
    [unreadOnly],
  )

  useEffect(() => {
    setItems(null)
    load(0).catch(() => setItems([]))
  }, [load])

  const open = async (n) => {
    if (!n.is_read) {
      await api.markRead(n.id).catch(() => {})
      setItems((list) => list.map((x) => (x.id === n.id ? { ...x, is_read: true } : x)))
      refreshNotifications()
    }
    if (n.link) navigate(n.link)
  }

  const markAll = async () => {
    await api.markAllRead()
    setItems((list) => list.map((x) => ({ ...x, is_read: true })))
    refreshNotifications()
  }

  return (
    <div>
      <div className="page-head">
        <h1>Notifications</h1>
        <div className="row">
          <label className="checkbox">
            <input type="checkbox" checked={unreadOnly} onChange={(e) => setUnreadOnly(e.target.checked)} />
            Unread only
          </label>
          <button className="btn btn-ghost" onClick={markAll}>
            Mark all as read
          </button>
        </div>
      </div>
      {!items ? (
        <Loader />
      ) : items.length === 0 ? (
        <EmptyState title="You're all caught up" />
      ) : (
        <div className="card notif-list">
          {items.map((n) => (
            <button key={n.id} className={`notif-item ${n.is_read ? '' : 'unread'}`} onClick={() => open(n)}>
              <div className="notif-row">
                <span className={`badge badge-type-${n.type}`}>{n.type}</span>
                <span className="muted small">{formatDate(n.created_at)}</span>
              </div>
              <div className="notif-title">{n.title}</div>
              <div className="notif-msg">{n.message}</div>
            </button>
          ))}
          {hasMore && (
            <button className="btn btn-ghost btn-block" onClick={() => load(items.length)}>
              Load more
            </button>
          )}
        </div>
      )}
    </div>
  )
}
