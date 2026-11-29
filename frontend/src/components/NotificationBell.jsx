import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { timeAgo } from '../utils/format'

const POLL_MS = 15000

export const refreshNotifications = () => window.dispatchEvent(new Event('notifications:refresh'))

export default function NotificationBell() {
  const { user, refreshUser } = useAuth()
  const toast = useToast()
  const navigate = useNavigate()
  const [count, setCount] = useState(0)
  const [open, setOpen] = useState(false)
  const [items, setItems] = useState([])
  const lastCount = useRef(null)
  const ref = useRef(null)

  const poll = useCallback(async () => {
    try {
      const { count: c } = await api.unreadCount()
      if (lastCount.current !== null && c > lastCount.current) {
        const latest = await api.notifications({ unread_only: true, limit: c - lastCount.current })
        latest.slice(0, 3).forEach((n) => toast.info(`${n.title}: ${n.message}`))
        refreshUser()
      }
      lastCount.current = c
      setCount(c)
    } catch {
      /* ignore polling errors */
    }
  }, [toast, refreshUser])

  useEffect(() => {
    if (!user) return undefined
    lastCount.current = null
    poll()
    const timer = setInterval(() => {
      if (document.visibilityState === 'visible') poll()
    }, POLL_MS)
    window.addEventListener('notifications:refresh', poll)
    return () => {
      clearInterval(timer)
      window.removeEventListener('notifications:refresh', poll)
    }
  }, [user?.id, poll])

  useEffect(() => {
    const onClick = (e) => {
      if (ref.current && !ref.current.contains(e.target)) setOpen(false)
    }
    const onKey = (e) => {
      if (e.key === 'Escape') setOpen(false)
    }
    document.addEventListener('mousedown', onClick)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onClick)
      document.removeEventListener('keydown', onKey)
    }
  }, [])

  const toggle = async () => {
    const next = !open
    setOpen(next)
    if (next) {
      try {
        setItems(await api.notifications({ limit: 8 }))
      } catch {
        setItems([])
      }
    }
  }

  const openItem = async (n) => {
    setOpen(false)
    if (!n.is_read) {
      await api.markRead(n.id).catch(() => {})
      poll()
    }
    if (n.link) navigate(n.link)
  }

  const markAll = async () => {
    await api.markAllRead()
    setItems((list) => list.map((n) => ({ ...n, is_read: true })))
    lastCount.current = 0
    setCount(0)
  }

  return (
    <div className="bell" ref={ref}>
      <button className="icon-btn" onClick={toggle} aria-label={`Notifications (${count} unread)`}>
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" aria-hidden="true">
          <path d="M18 8a6 6 0 0 0-12 0c0 7-3 9-3 9h18s-3-2-3-9" />
          <path d="M13.73 21a2 2 0 0 1-3.46 0" />
        </svg>
        {count > 0 && <span className="count-badge">{count > 99 ? '99+' : count}</span>}
      </button>
      {open && (
        <div className="dropdown notif-dropdown">
          <div className="dropdown-head">
            <strong>Notifications</strong>
            {count > 0 && (
              <button className="link-btn" onClick={markAll}>
                Mark all read
              </button>
            )}
          </div>
          {items.length === 0 ? (
            <div className="muted pad">No notifications yet</div>
          ) : (
            items.map((n) => (
              <button key={n.id} className={`notif-item ${n.is_read ? '' : 'unread'}`} onClick={() => openItem(n)}>
                <div className="notif-title">{n.title}</div>
                <div className="notif-msg">{n.message}</div>
                <div className="muted small">{timeAgo(n.created_at)}</div>
              </button>
            ))
          )}
          <Link className="dropdown-foot" to="/notifications" onClick={() => setOpen(false)}>
            View all
          </Link>
        </div>
      )}
    </div>
  )
}
