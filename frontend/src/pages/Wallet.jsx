import { useEffect, useState } from 'react'
import { api } from '../api/client'
import Loader, { EmptyState } from '../components/Loader'
import { refreshNotifications } from '../components/NotificationBell'
import PaymentOptions, { initialPayment, toPaymentPayload, usePaymentProcessor } from '../components/PaymentOptions'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { formatDate, formatINR } from '../utils/format'

const QUICK = [500, 1000, 2000, 5000, 10000]
const TOPUP_METHODS = ['upi', 'card', 'netbanking']

export default function Wallet() {
  const { user, refreshUser } = useAuth()
  const toast = useToast()
  const [wallet, setWallet] = useState(null)
  const [amount, setAmount] = useState('')
  const [payment, setPayment] = useState(() => initialPayment('upi'))
  const { runPayment, overlay } = usePaymentProcessor()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.wallet().then(setWallet).catch((e) => setError(e.message))
  }, [])

  const topUp = async (e) => {
    e.preventDefault()
    setBusy(true)
    try {
      const value = Number(amount)
      const updated = await runPayment(payment, value, () => api.topUp(value, toPaymentPayload(payment)))
      setWallet(updated)
      setAmount('')
      toast.success(`${formatINR(amount)} added to your wallet`)
      refreshUser()
      refreshNotifications()
    } catch (err) {
      toast.error(err.message)
    } finally {
      setBusy(false)
    }
  }

  if (error) return <div className="alert alert-error">{error}</div>
  if (!wallet) return <Loader />

  const isCustomer = user.role === 'customer'

  return (
    <div>
      <h1>Wallet</h1>
      <div className="wallet-layout">
        <div className="card wallet-balance">
          <span className="muted">Available balance</span>
          <div className="balance">{formatINR(wallet.balance)}</div>
          <span className="muted small">
            {isCustomer ? 'Use your wallet balance to pay for orders.' : 'Earnings from delivered orders are credited here.'}
          </span>
        </div>

        {isCustomer && (
          <form className="card" onSubmit={topUp}>
            <h3>Add money</h3>
            <div className="chips">
              {QUICK.map((q) => (
                <button type="button" key={q} className={`chip ${Number(amount) === q ? 'active' : ''}`} onClick={() => setAmount(String(q))}>
                  +{formatINR(q)}
                </button>
              ))}
            </div>
            <label>
              Amount (₹)
              <input type="number" required min="1" max="100000" step="0.01" value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="Enter amount" />
            </label>
            <h3>Payment method</h3>
            <PaymentOptions value={payment} onChange={setPayment} methods={TOPUP_METHODS} amount={Number(amount) || 0} />
            <button className="btn btn-primary btn-block" disabled={busy || !amount}>
              {busy ? 'Processing...' : `Add ${amount ? formatINR(amount) : 'money'}`}
            </button>
            <p className="muted small center">Demo mode: no real money is charged. Max ₹1,00,000 per top-up.</p>
          </form>
        )}
      </div>
      {overlay}

      <div className="card">
        <h3>Transaction history</h3>
        {wallet.transactions.length === 0 ? (
          <EmptyState title="No transactions yet" />
        ) : (
          <div className="table-wrap">
            <table className="table">
              <thead>
                <tr>
                  <th>Date</th>
                  <th>Description</th>
                  <th className="right">Amount</th>
                  <th className="right">Balance</th>
                </tr>
              </thead>
              <tbody>
                {wallet.transactions.map((t) => (
                  <tr key={t.id}>
                    <td className="muted small">{formatDate(t.created_at)}</td>
                    <td>{t.description}</td>
                    <td className={`right ${t.type === 'credit' ? 'text-success' : 'text-error'}`}>
                      {t.type === 'credit' ? '+' : '−'}
                      {formatINR(t.amount)}
                    </td>
                    <td className="right">{formatINR(t.balance_after)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>
    </div>
  )
}
