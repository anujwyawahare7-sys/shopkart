import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { formatINR } from '../utils/format'

export const COD_LIMIT = 50000

export const BANKS = {
  SBI: 'State Bank of India',
  HDFC: 'HDFC Bank',
  ICICI: 'ICICI Bank',
  AXIS: 'Axis Bank',
  KOTAK: 'Kotak Mahindra Bank',
  PNB: 'Punjab National Bank',
  BOB: 'Bank of Baroda',
  YES: 'Yes Bank',
}
const POPULAR_BANKS = ['SBI', 'HDFC', 'ICICI', 'AXIS']

const UPI_APPS = [
  { name: 'Google Pay', handle: 'okaxis' },
  { name: 'PhonePe', handle: 'ybl' },
  { name: 'Paytm', handle: 'paytm' },
  { name: 'BHIM', handle: 'upi' },
]

const OPTIONS = {
  wallet: { title: 'ShopKart Wallet', icon: '👛' },
  upi: { title: 'UPI', subtitle: 'Google Pay, PhonePe, Paytm & more', icon: '📲' },
  card: { title: 'Credit / Debit Card', subtitle: 'Visa, Mastercard, RuPay, Amex', icon: '💳' },
  netbanking: { title: 'Net Banking', subtitle: 'All major Indian banks', icon: '🏦' },
  cod: { title: 'Cash on Delivery', subtitle: 'Pay when your order arrives', icon: '💵' },
}

export const initialPayment = (method = 'upi') => ({
  method,
  upi_id: '',
  card_number: '',
  expiry: '',
  cvv: '',
  name_on_card: '',
  bank: '',
})

/** Builds the API payload for the selected method only (other fields are dropped). */
export function toPaymentPayload(p) {
  switch (p.method) {
    case 'upi':
      return { method: 'upi', upi_id: p.upi_id.trim() }
    case 'card':
      return {
        method: 'card',
        card_number: p.card_number.replace(/\s/g, ''),
        expiry: p.expiry,
        cvv: p.cvv,
        name_on_card: p.name_on_card.trim(),
      }
    case 'netbanking':
      return { method: 'netbanking', bank: p.bank }
    default:
      return { method: p.method }
  }
}

export function cardBrand(digits) {
  if (/^3[47]/.test(digits)) return 'Amex'
  if (/^4/.test(digits)) return 'Visa'
  const four = Number(digits.slice(0, 4))
  if (/^5[1-5]/.test(digits) || (four >= 2221 && four <= 2720)) return 'Mastercard'
  if (/^(60|65|81|82|508|353|356)/.test(digits)) return 'RuPay'
  return null
}

const formatCardNumber = (value) =>
  value
    .replace(/\D/g, '')
    .slice(0, 19)
    .replace(/(\d{4})(?=\d)/g, '$1 ')

function formatExpiry(value, previous) {
  const digits = value.replace(/\D/g, '').slice(0, 4)
  if (digits.length <= 2) {
    // add the slash automatically, but let backspace remove it
    return digits.length === 2 && value.length > previous.length ? `${digits}/` : digits
  }
  return `${digits.slice(0, 2)}/${digits.slice(2)}`
}

/** Payment method picker with method-specific (simulated) detail forms. */
export default function PaymentOptions({ value, onChange, methods = Object.keys(OPTIONS), amount = 0, walletBalance = 0 }) {
  const set = (patch) => onChange({ ...value, ...patch })

  const disabledReason = (m) => {
    if (m === 'wallet' && walletBalance < amount) return `Balance ${formatINR(walletBalance)} is not enough`
    if (m === 'cod' && amount > COD_LIMIT) return `Available for orders up to ${formatINR(COD_LIMIT)}`
    return null
  }

  // If the current method becomes unavailable (e.g. cart total changed), fall back to the first usable one.
  useEffect(() => {
    if (disabledReason(value.method) || !methods.includes(value.method)) {
      const next = methods.find((m) => !disabledReason(m))
      if (next && next !== value.method) set({ method: next })
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [amount, walletBalance, value.method])

  return (
    <div className="pay-options" role="radiogroup" aria-label="Payment method">
      {methods.map((m) => {
        const opt = OPTIONS[m]
        const reason = disabledReason(m)
        const selected = value.method === m
        return (
          <div key={m} className={`pay-option ${selected ? 'selected' : ''} ${reason ? 'disabled' : ''}`}>
            <label className="pay-option-head">
              <input type="radio" name="payment-method" value={m} checked={selected} disabled={!!reason} onChange={() => set({ method: m })} />
              <span className="pay-icon" aria-hidden="true">
                {opt.icon}
              </span>
              <span className="pay-title">
                <strong>{opt.title}</strong>
                <span className="muted small">
                  {m === 'wallet' ? `Balance: ${formatINR(walletBalance)}` : opt.subtitle}
                </span>
              </span>
            </label>
            {reason && (
              <div className="pay-body small text-error">
                {reason}
                {m === 'wallet' && (
                  <>
                    {' '}
                    · <Link to="/wallet">Add money</Link>
                  </>
                )}
              </div>
            )}
            {selected && !reason && <MethodForm method={m} value={value} set={set} amount={amount} walletBalance={walletBalance} />}
          </div>
        )
      })}
      <details className="sandbox-hint small">
        <summary>Test payment details (sandbox)</summary>
        <ul>
          <li>
            Card <code>4242 4242 4242 4242</code> succeeds · <code>4000 0000 0000 0002</code> is declined ·{' '}
            <code>4000 0000 0000 9995</code> has insufficient funds. Use any future expiry and any CVV.
          </li>
          <li>
            Any valid UPI ID succeeds (e.g. <code>name@okaxis</code>); IDs starting with <code>fail@</code> are declined.
          </li>
          <li>No real money is charged.</li>
        </ul>
      </details>
    </div>
  )
}

function MethodForm({ method, value, set, amount, walletBalance }) {
  if (method === 'wallet') {
    return (
      <div className="pay-body small muted">
        {formatINR(amount)} will be debited instantly. Remaining balance: {formatINR(walletBalance - amount)}
      </div>
    )
  }

  if (method === 'cod') {
    return (
      <div className="pay-body small muted">
        Pay {formatINR(amount)} in cash or via UPI to the delivery partner when your order arrives.
      </div>
    )
  }

  if (method === 'upi') {
    const localPart = value.upi_id.split('@')[0]
    return (
      <div className="pay-body">
        <div className="chips">
          {UPI_APPS.map((app) => (
            <button
              type="button"
              key={app.handle}
              className={`chip ${value.upi_id.endsWith(`@${app.handle}`) ? 'active' : ''}`}
              onClick={() => set({ upi_id: `${localPart}@${app.handle}` })}
            >
              {app.name}
            </button>
          ))}
        </div>
        <label>
          UPI ID
          <input
            required
            autoComplete="off"
            maxLength={100}
            pattern={'[a-zA-Z0-9._\\-]{2,64}@[a-zA-Z][a-zA-Z0-9]{1,31}'}
            title="Enter a valid UPI ID, e.g. name@okaxis"
            placeholder="yourname@okaxis"
            value={value.upi_id}
            onChange={(e) => set({ upi_id: e.target.value.trim() })}
          />
        </label>
        <p className="muted small">A payment request will be sent to your UPI app.</p>
      </div>
    )
  }

  if (method === 'card') {
    const digits = value.card_number.replace(/\s/g, '')
    const brand = cardBrand(digits)
    const cvvLength = brand === 'Amex' ? 4 : 3
    return (
      <div className="pay-body">
        <label>
          Card number
          <div className="input-with-tag">
            <input
              required
              inputMode="numeric"
              autoComplete="cc-number"
              placeholder="1234 5678 9012 3456"
              pattern="[0-9 ]{14,23}"
              title="Enter a valid card number"
              value={value.card_number}
              onChange={(e) => set({ card_number: formatCardNumber(e.target.value) })}
            />
            {brand && <span className="card-brand">{brand}</span>}
          </div>
        </label>
        <div className="grid-2">
          <label>
            Expiry (MM/YY)
            <input
              required
              inputMode="numeric"
              autoComplete="cc-exp"
              placeholder="MM/YY"
              pattern="(0[1-9]|1[0-2])/[0-9]{2}"
              title="Expiry in MM/YY format"
              value={value.expiry}
              onChange={(e) => set({ expiry: formatExpiry(e.target.value, value.expiry) })}
            />
          </label>
          <label>
            CVV
            <input
              required
              type="password"
              inputMode="numeric"
              autoComplete="cc-csc"
              placeholder={cvvLength === 4 ? '••••' : '•••'}
              pattern={`[0-9]{${cvvLength}}`}
              title={`${cvvLength} digit security code`}
              maxLength={cvvLength}
              value={value.cvv}
              onChange={(e) => set({ cvv: e.target.value.replace(/\D/g, '').slice(0, cvvLength) })}
            />
          </label>
        </div>
        <label>
          Name on card
          <input
            required
            autoComplete="cc-name"
            minLength={2}
            maxLength={60}
            value={value.name_on_card}
            onChange={(e) => set({ name_on_card: e.target.value })}
          />
        </label>
        <p className="muted small">🔒 Card details are only used to simulate the payment and are never stored.</p>
      </div>
    )
  }

  // netbanking
  return (
    <div className="pay-body">
      <div className="bank-grid">
        {POPULAR_BANKS.map((code) => (
          <button type="button" key={code} className={`bank-tile ${value.bank === code ? 'active' : ''}`} onClick={() => set({ bank: code })}>
            <strong>{code}</strong>
            <span className="small muted">{BANKS[code]}</span>
          </button>
        ))}
      </div>
      <label>
        Or choose another bank
        <select required value={value.bank} onChange={(e) => set({ bank: e.target.value })}>
          <option value="">Select your bank</option>
          {Object.entries(BANKS).map(([code, name]) => (
            <option key={code} value={code}>
              {name}
            </option>
          ))}
        </select>
      </label>
      <p className="muted small">You will be redirected to your bank's secure page to authorise the payment.</p>
    </div>
  )
}

const sleep = (ms) => new Promise((r) => setTimeout(r, ms))

function gatewaySteps(payment) {
  switch (payment.method) {
    case 'upi':
      return [`Sending payment request to ${payment.upi_id}`, 'Waiting for approval in your UPI app', 'Confirming payment']
    case 'card': {
      const brand = cardBrand(payment.card_number.replace(/\s/g, '')) || 'card'
      return ['Connecting to secure payment gateway', `Authorising with ${brand} network`, 'Verifying OTP with your bank']
    }
    case 'netbanking':
      return [`Redirecting to ${BANKS[payment.bank] || 'your bank'}`, 'Authenticating', 'Confirming payment']
    case 'wallet':
      return ['Debiting your ShopKart wallet']
    default:
      return ['Confirming your order']
  }
}

/**
 * Shows a simulated payment-gateway overlay, then executes `run()`.
 * Usage: const order = await runPayment(payment, amount, () => api.checkout(...))
 */
export function usePaymentProcessor() {
  const [state, setState] = useState(null) // { steps, index, amount, method }

  const runPayment = async (payment, amount, run) => {
    const steps = gatewaySteps(payment)
    const online = ['upi', 'card', 'netbanking'].includes(payment.method)
    try {
      for (let i = 0; i < steps.length; i++) {
        setState({ steps, index: i, amount, method: payment.method })
        await sleep(online ? 700 : 350)
      }
      return await run()
    } finally {
      setState(null)
    }
  }

  const overlay = state ? <PaymentOverlay {...state} /> : null
  return { runPayment, overlay, processing: !!state }
}

function PaymentOverlay({ steps, index, amount, method }) {
  return (
    <div className="modal-backdrop" role="alertdialog" aria-live="assertive" aria-label="Processing payment">
      <div className="modal payment-modal">
        <div className="gateway-brand">
          <span>🔒 ShopKart Secure Pay</span>
          <span className="muted small">Sandbox</span>
        </div>
        <div className="spinner big" aria-hidden="true" />
        <div className="payment-amount">{formatINR(amount)}</div>
        <ul className="gateway-steps">
          {steps.map((s, i) => (
            <li key={s} className={i < index ? 'done' : i === index ? 'active' : ''}>
              {i < index ? '✓' : i === index ? '•' : '○'} {s}
              {i === index ? '…' : ''}
            </li>
          ))}
        </ul>
        <p className="muted small">
          {method === 'cod' ? 'Placing your order.' : 'Please do not close or refresh this window.'}
        </p>
      </div>
    </div>
  )
}
