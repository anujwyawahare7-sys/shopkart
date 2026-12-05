import { Fragment, useCallback, useEffect, useRef, useState } from 'react'
import { Link, useNavigate } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useCart } from '../context/CartContext'
import { useToast } from '../context/ToastContext'
import { formatINR, formatDay, STATUS_LABELS } from '../utils/format'
import { OPEN_CHAT_EVENT } from '../utils/chat'
import { canListen, canSpeak, listen, speak, stopSpeaking } from '../utils/voice'
import ProductImage from './ProductImage'
import { RatingSummary } from './StarRating'

const MAX_LEN = 500
const MAX_STORED = 40
const MAX_CONTEXT = 8 // previous messages sent along so follow-up questions make sense
const BOT_NAME = 'Kira'
const VOICE_KEY = 'shopkart_chat_voice'
let nextId = 1

const storageKey = (user) => `shopkart_chat_${user ? user.id : 'guest'}`
const isInternalPath = (to) => typeof to === 'string' && to.startsWith('/') && !to.startsWith('//')

function conversationContext(messages) {
  return messages
    .filter((m) => !m.error && (m.from === 'user' ? m.text : m.reply))
    .slice(-MAX_CONTEXT)
    .map((m) => ({ role: m.from === 'user' ? 'user' : 'bot', text: String(m.from === 'user' ? m.text : m.reply).slice(0, 1000) }))
}

function loadHistory(key) {
  try {
    const saved = JSON.parse(sessionStorage.getItem(key) || 'null')
    if (Array.isArray(saved) && saved.length) {
      nextId = Math.max(nextId, ...saved.map((m) => (Number.isFinite(m.id) ? m.id + 1 : 0)))
      return saved
    }
  } catch {
    /* corrupted storage – start fresh */
  }
  return null
}

function saveHistory(key, messages) {
  try {
    sessionStorage.setItem(key, JSON.stringify(messages.slice(-MAX_STORED)))
  } catch {
    /* storage full or disabled – history just won't persist */
  }
}

/** Renders **bold**, _italic_ and line breaks as React elements (never as raw HTML). */
function RichText({ text }) {
  return String(text || '')
    .split('\n')
    .map((line, li) => (
      <Fragment key={li}>
        {li > 0 && <br />}
        {line.split(/(\*\*[^*]+\*\*|\b_[^_]+_\b)/g).map((part, pi) => {
          if (/^\*\*[^*]+\*\*$/.test(part)) return <strong key={pi}>{part.slice(2, -2)}</strong>
          if (/^_[^_]+_$/.test(part)) return <em key={pi}>{part.slice(1, -1)}</em>
          return part
        })}
      </Fragment>
    ))
}

function BotAvatar({ size = 32 }) {
  return (
    <span className="chat-avatar" style={{ width: size, height: size }} aria-hidden="true">
      <svg viewBox="0 0 24 24" width={size * 0.55} height={size * 0.55} fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
        <path d="M12 3l1.9 4.6L18.5 9.5l-4.6 1.9L12 16l-1.9-4.6L5.5 9.5l4.6-1.9z" />
        <path d="M19 15l.8 1.9 1.9.8-1.9.8L19 20.5l-.8-2-1.9-.8 1.9-.8z" />
      </svg>
    </span>
  )
}

function ChatProduct({ product, canBuy, adding, onAdd, onOpen }) {
  const out = product.stock === 0
  return (
    <div className="chat-product">
      <Link to={`/products/${product.id}`} className="chat-product-link" onClick={onOpen}>
        <ProductImage src={product.image_url} name={product.name} className="chat-product-img" />
        <div className="chat-product-info">
          <span className="chat-product-name">{product.name}</span>
          <RatingSummary avg={product.rating_avg} count={product.rating_count} />
          <span className="chat-product-price">{formatINR(product.price)}</span>
          {out && <span className="stock out">Out of stock</span>}
        </div>
      </Link>
      {canBuy && (
        <button
          type="button"
          className="chat-add"
          disabled={out || adding}
          onClick={() => onAdd(product)}
          aria-label={`Add ${product.name} to cart`}
          title={out ? 'Out of stock' : 'Add to cart'}
        >
          {adding ? '…' : '+'}
        </button>
      )}
    </div>
  )
}

function ChatOrder({ order, onOpen }) {
  return (
    <Link to={`/orders/${order.id}`} className="chat-order" onClick={onOpen}>
      <div className="chat-order-top">
        <strong>Order #{order.id}</strong>
        <span className={`badge badge-${order.status}`}>{STATUS_LABELS[order.status] || order.status}</span>
      </div>
      <div className="chat-order-name">{order.headline}</div>
      <div className="muted small">
        {formatDay(order.created_at)} · {order.item_count} item{order.item_count !== 1 ? 's' : ''} · {formatINR(order.total_amount)}
      </div>
      {order.latest_update && <div className="chat-order-update small">{order.latest_update}</div>}
    </Link>
  )
}

export default function ChatWidget() {
  const { user } = useAuth()
  const { addItem } = useCart()
  const toast = useToast()
  const navigate = useNavigate()
  const key = storageKey(user)

  const [open, setOpen] = useState(false)
  const [owner, setOwner] = useState(key) // which user's conversation `messages` belongs to
  const [allMessages, setMessages] = useState(() => loadHistory(key) || [])
  const messages = owner === key ? allMessages : []
  const [input, setInput] = useState('')
  const [sending, setSending] = useState(false)
  const [unread, setUnread] = useState(false)
  const [addingId, setAddingId] = useState(null)
  const [listening, setListening] = useState(false)
  const [voiceOn, setVoiceOn] = useState(() => canSpeak && localStorage.getItem(VOICE_KEY) === '1')
  const [speaking, setSpeaking] = useState(false)

  const keyRef = useRef(key)
  const listRef = useRef(null)
  const inputRef = useRef(null)
  const launcherRef = useRef(null)
  const recognizerRef = useRef(null)
  const openRef = useRef(open)
  openRef.current = open
  const messagesRef = useRef(messages)
  messagesRef.current = messages
  const voiceOnRef = useRef(voiceOn)
  voiceOnRef.current = voiceOn

  const canBuy = user?.role === 'customer'
  const suggestions = [...messages].reverse().find((m) => m.from === 'bot')?.suggestions || []

  // Switch conversations when the user logs in / out. A signed-in user's chat can contain
  // order and wallet details, so it is not kept around after they log out or switch accounts.
  useEffect(() => {
    const prev = keyRef.current
    if (prev !== key && prev !== storageKey(null)) sessionStorage.removeItem(prev)
    keyRef.current = key
    const rec = recognizerRef.current
    recognizerRef.current = null
    rec?.abort()
    setListening(false)
    stopSpeaking()
    setMessages(loadHistory(key) || [])
    setOwner(key)
    setSending(false)
    setInput('')
  }, [key])

  // Fetch the greeting the first time the chat is opened for this user.
  useEffect(() => {
    if (!open || owner !== key || messages.length) return
    const forKey = key
    api
      .chatWelcome()
      .then((res) => {
        if (keyRef.current === forKey) setMessages((m) => (m.length ? m : [{ id: nextId++, from: 'bot', ...res }]))
      })
      .catch(() => {
        if (keyRef.current === forKey)
          setMessages((m) => (m.length ? m : [{ id: nextId++, from: 'bot', reply: `Hi! I'm ${BOT_NAME}, your ShopKart assistant. How can I help?`, suggestions: [] }]))
      })
  }, [open, messages.length, key, owner])

  useEffect(() => {
    if (owner === key && allMessages.length) saveHistory(key, allMessages)
  }, [allMessages, key, owner])

  useEffect(() => {
    if (!open) return
    const el = listRef.current
    if (el) el.scrollTo({ top: el.scrollHeight, behavior: 'smooth' })
  }, [messages, sending, open])

  useEffect(() => {
    if (!open) return
    setUnread(false)
    const t = setTimeout(() => inputRef.current?.focus(), 60)
    const onKey = (e) => {
      if (e.key === 'Escape') {
        setOpen(false)
        launcherRef.current?.focus()
      }
    }
    document.addEventListener('keydown', onKey)
    return () => {
      clearTimeout(t)
      document.removeEventListener('keydown', onKey)
    }
  }, [open])

  const say = useCallback((text) => {
    setSpeaking(true)
    speak(text, { onEnd: () => setSpeaking(false) })
  }, [])

  // Cancels listening without sending anything.
  const stopMic = useCallback(() => {
    const rec = recognizerRef.current
    recognizerRef.current = null
    rec?.abort()
    setListening(false)
  }, [])

  const send = useCallback(
    async (raw, { viaVoice = false } = {}) => {
      const text = String(raw || '').trim().slice(0, MAX_LEN)
      if (!text || sending) return
      const forKey = keyRef.current
      const history = conversationContext(messagesRef.current)
      setInput('')
      setSending(true)
      stopSpeaking()
      setMessages((m) => [...m, { id: nextId++, from: 'user', text, viaVoice }])
      let reply
      try {
        reply = { from: 'bot', ...(await api.chat(text, history)) }
      } catch (err) {
        reply = {
          from: 'bot',
          error: true,
          retry: text,
          reply: err.status === 429 ? "You're sending messages a little fast – please wait a moment and try again." : err.message,
          suggestions: [],
        }
      }
      if (keyRef.current !== forKey) return // user changed while waiting
      setMessages((m) => [...m, { id: nextId++, ...reply }])
      setSending(false)
      if (!openRef.current) setUnread(true)
      else if (canSpeak && (viaVoice || voiceOnRef.current)) say(reply.reply)
    },
    [sending, say],
  )

  // Stop the microphone and speech when the panel closes or the widget unmounts.
  useEffect(() => {
    if (open) return
    stopMic()
    stopSpeaking()
  }, [open, stopMic])
  useEffect(
    () => () => {
      recognizerRef.current?.abort()
      stopSpeaking()
    },
    [],
  )

  const sendRef = useRef(send)
  sendRef.current = send

  const toggleMic = () => {
    if (listening) {
      recognizerRef.current?.stop() // finishes and sends what was heard so far
      return
    }
    stopSpeaking()
    try {
      const rec = listen({
        onText: (text) => {
          if (recognizerRef.current === rec) setInput(text.slice(0, MAX_LEN))
        },
        onEnd: (finalText) => {
          if (recognizerRef.current !== rec) return // cancelled
          recognizerRef.current = null
          setListening(false)
          if (finalText) sendRef.current(finalText, { viaVoice: true })
        },
        onError: (code) => {
          if (code === 'not-allowed' || code === 'service-not-allowed')
            toast.error('Microphone access is blocked. Allow it in your browser to talk to Kira.')
          else if (code === 'network') toast.error('Voice input needs an internet connection.')
          else if (code === 'audio-capture') toast.error('No microphone was found.')
        },
      })
      recognizerRef.current = rec
      setListening(true)
      setInput('')
    } catch {
      toast.error('Voice input is not available right now.')
    }
  }

  const toggleVoice = () => {
    const next = !voiceOn
    setVoiceOn(next)
    localStorage.setItem(VOICE_KEY, next ? '1' : '0')
    if (!next) stopSpeaking()
  }

  useEffect(() => {
    const onOpen = (e) => {
      setOpen(true)
      if (e.detail?.message) send(e.detail.message)
    }
    window.addEventListener(OPEN_CHAT_EVENT, onOpen)
    return () => window.removeEventListener(OPEN_CHAT_EVENT, onOpen)
  }, [send])

  const handleAdd = async (product) => {
    setAddingId(product.id)
    try {
      await addItem(product.id, 1)
      toast.success(`${product.name} added to cart`)
    } catch (err) {
      toast.error(err.message)
    } finally {
      setAddingId(null)
    }
  }

  const closeOnSmallScreens = () => {
    if (window.matchMedia('(max-width: 640px)').matches) setOpen(false)
  }

  const go = (to) => {
    if (!isInternalPath(to)) return
    navigate(to)
    closeOnSmallScreens()
  }

  const reset = () => {
    stopMic()
    stopSpeaking()
    sessionStorage.removeItem(key)
    setMessages([])
  }

  if (user?.role === 'admin') return null

  return (
    <div className={`chat-widget${open ? ' is-open' : ''}`}>
      <section className="chat-panel" role="dialog" aria-label={`${BOT_NAME} – shopping assistant`} aria-hidden={!open} inert={open ? undefined : ''}>
        <header className="chat-header">
          <BotAvatar size={40} />
          <div className="chat-title">
            <strong>{BOT_NAME}</strong>
            <span className="chat-status">
              <i /> {speaking ? 'Speaking…' : listening ? 'Listening…' : 'Online · ShopKart assistant'}
            </span>
          </div>
          {canSpeak && (
            <button
              type="button"
              className={`chat-icon-btn${voiceOn ? ' is-active' : ''}`}
              onClick={toggleVoice}
              title={voiceOn ? 'Stop reading replies aloud' : 'Read replies aloud'}
              aria-label="Read replies aloud"
              aria-pressed={voiceOn}
            >
              <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M11 5L6 9H2v6h4l5 4z" />
                {voiceOn ? <path d="M15.5 8.5a5 5 0 0 1 0 7M19 5a10 10 0 0 1 0 14" /> : <path d="M22 9l-6 6M16 9l6 6" />}
              </svg>
            </button>
          )}
          <button type="button" className="chat-icon-btn" onClick={reset} title="Start a new chat" aria-label="Start a new chat">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M3 12a9 9 0 1 0 3-6.7L3 8" />
              <path d="M3 3v5h5" />
            </svg>
          </button>
          <button type="button" className="chat-icon-btn" onClick={() => setOpen(false)} title="Close" aria-label="Close chat">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round">
              <path d="M6 6l12 12M18 6L6 18" />
            </svg>
          </button>
        </header>

        <div className="chat-messages" ref={listRef} aria-live="polite" aria-busy={sending}>
          {messages.map((m) =>
            m.from === 'user' ? (
              <div key={m.id} className="chat-row user">
                <div className="chat-bubble user">
                  {m.viaVoice && (
                    <svg className="chat-voice-mark" viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round" aria-label="Spoken">
                      <rect x="9" y="3" width="6" height="11" rx="3" />
                      <path d="M5 11a7 7 0 0 0 14 0M12 18v3" />
                    </svg>
                  )}
                  {m.text}
                </div>
              </div>
            ) : (
              <div key={m.id} className="chat-row bot">
                <BotAvatar size={28} />
                <div className="chat-bot-content">
                  <div className={`chat-bubble bot${m.error ? ' error' : ''}`}>
                    <RichText text={m.reply} />
                    {m.error && m.retry && (
                      <button type="button" className="chat-retry" onClick={() => send(m.retry)} disabled={sending}>
                        Try again
                      </button>
                    )}
                  </div>
                  {(m.intent === 'assistant' || (canSpeak && !m.error)) && (
                    <div className="chat-meta">
                      {m.intent === 'assistant' && <span className="chat-ai-tag">✦ AI answer</span>}
                      {canSpeak && !m.error && (
                        <button type="button" className="chat-listen" onClick={() => say(m.reply)} aria-label="Read this reply aloud" title="Read aloud">
                          <svg viewBox="0 0 24 24" width="13" height="13" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                            <path d="M11 5L6 9H2v6h4l5 4z" />
                            <path d="M15.5 8.5a5 5 0 0 1 0 7" />
                          </svg>
                          Listen
                        </button>
                      )}
                    </div>
                  )}
                  {m.products?.length > 0 && (
                    <div className="chat-products">
                      {m.products.map((p) => (
                        <ChatProduct key={p.id} product={p} canBuy={canBuy} adding={addingId === p.id} onAdd={handleAdd} onOpen={closeOnSmallScreens} />
                      ))}
                    </div>
                  )}
                  {m.orders?.length > 0 && (
                    <div className="chat-orders">
                      {m.orders.map((o) => (
                        <ChatOrder key={o.id} order={o} onOpen={closeOnSmallScreens} />
                      ))}
                    </div>
                  )}
                  {m.actions?.length > 0 && (
                    <div className="chat-actions">
                      {m.actions.filter((a) => isInternalPath(a.to)).map((a) => (
                        <button key={`${a.label}-${a.to}`} type="button" className="chat-action" onClick={() => go(a.to)}>
                          {a.label} <span aria-hidden="true">→</span>
                        </button>
                      ))}
                    </div>
                  )}
                </div>
              </div>
            ),
          )}
          {sending && (
            <div className="chat-row bot">
              <BotAvatar size={28} />
              <div className="chat-bubble bot chat-typing" aria-label={`${BOT_NAME} is typing`}>
                <span />
                <span />
                <span />
              </div>
            </div>
          )}
        </div>

        {suggestions.length > 0 && !sending && (
          <div className="chat-suggestions">
            {suggestions.map((s) => (
              <button key={s} type="button" className="chat-chip" onClick={() => send(s)}>
                {s}
              </button>
            ))}
          </div>
        )}

        <form
          className={`chat-input${listening ? ' is-listening' : ''}`}
          onSubmit={(e) => {
            e.preventDefault()
            if (listening) stopMic()
            send(input)
          }}
        >
          <input
            ref={inputRef}
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder={listening ? 'Listening… speak now' : `Ask ${BOT_NAME} anything…`}
            maxLength={MAX_LEN}
            aria-label="Message"
            autoComplete="off"
          />
          {canListen && (
            <button
              type="button"
              className={`chat-mic${listening ? ' is-listening' : ''}`}
              onClick={toggleMic}
              disabled={sending}
              aria-label={listening ? 'Stop listening' : 'Speak your message'}
              aria-pressed={listening}
              title={listening ? 'Stop listening' : 'Speak'}
            >
              <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
                <rect x="9" y="2" width="6" height="12" rx="3" />
                <path d="M5 10a7 7 0 0 0 14 0M12 17v4M8 21h8" />
              </svg>
            </button>
          )}
          <button type="submit" className="chat-send" disabled={!input.trim() || sending} aria-label="Send message">
            <svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" strokeWidth="2.2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M22 2L11 13" />
              <path d="M22 2l-7 20-4-9-9-4z" />
            </svg>
          </button>
        </form>
        <div className="chat-footnote">Kira is an automated assistant · answers use live store data</div>
      </section>

      <button
        ref={launcherRef}
        type="button"
        className="chat-launcher"
        onClick={() => setOpen((o) => !o)}
        aria-label={open ? 'Close shopping assistant' : 'Open shopping assistant'}
        aria-expanded={open}
      >
        {unread && !open && <span className="chat-unread" aria-hidden="true" />}
        <svg className="chat-launcher-open" viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
          <path d="M21 11.5a8.4 8.4 0 0 1-9 8.4 9 9 0 0 1-3.8-.9L3 20l1.1-4.4A8.4 8.4 0 0 1 3 11.5 8.5 8.5 0 0 1 12 3a8.5 8.5 0 0 1 9 8.5z" />
          <path d="M8 11.5h.01M12 11.5h.01M16 11.5h.01" strokeWidth="3" />
        </svg>
        <svg className="chat-launcher-close" viewBox="0 0 24 24" width="24" height="24" fill="none" stroke="currentColor" strokeWidth="2.4" strokeLinecap="round">
          <path d="M6 6l12 12M18 6L6 18" />
        </svg>
      </button>
    </div>
  )
}
