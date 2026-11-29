import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { api } from '../api/client'
import { formatINR } from '../utils/format'
import Loader from './Loader'
import { Stars } from './StarRating'

const RANGES = [7, 30, 90]
const shortDate = (d) => new Date(`${d}T00:00:00`).toLocaleDateString('en-IN', { day: 'numeric', month: 'short' })

function SalesChart({ daily }) {
  const H = 170
  const PAD_TOP = 8
  const slot = 24
  const W = Math.max(daily.length * slot, 320)
  const step = W / daily.length
  const max = Math.max(1, ...daily.map((d) => Number(d.revenue)))
  const usable = H - PAD_TOP
  const labelEvery = Math.ceil(daily.length / 7)

  return (
    <div className="chart-wrap">
      <div className="chart-axis muted small">
        <span>{formatINR(max)}</span>
        <span>{formatINR(max / 2)}</span>
        <span>₹0</span>
      </div>
      <div className="chart-plot">
        <svg className="sales-chart" viewBox={`0 0 ${W} ${H}`} preserveAspectRatio="none" role="img" aria-label="Daily revenue chart">
          {[0, 0.5, 1].map((f) => (
            <line key={f} x1="0" x2={W} y1={PAD_TOP + usable * f} y2={PAD_TOP + usable * f} className="grid-line" />
          ))}
          {daily.map((d, i) => {
            const h = (Number(d.revenue) / max) * usable
            const x = i * step + step * 0.18
            return (
              <rect key={d.date} x={x} y={PAD_TOP + usable - h} width={step * 0.64} height={Math.max(h, Number(d.revenue) > 0 ? 2 : 0)} rx="2" className="bar-rect">
                <title>{`${shortDate(d.date)}: ${formatINR(d.revenue)} · ${d.units} units · ${d.orders} orders`}</title>
              </rect>
            )
          })}
        </svg>
        <div className="chart-xlabels muted" aria-hidden="true">
          {daily.map((d, i) =>
            i % labelEvery === 0 ? (
              <span key={d.date} style={{ left: `${((i + 0.5) / daily.length) * 100}%` }}>
                {shortDate(d.date)}
              </span>
            ) : null,
          )}
        </div>
      </div>
    </div>
  )
}

export default function SellerAnalytics() {
  const [days, setDays] = useState(30)
  const [data, setData] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    let active = true
    setData(null)
    setError('')
    api
      .sellerAnalytics(days)
      .then((d) => active && setData(d))
      .catch((e) => active && setError(e.message))
    return () => {
      active = false
    }
  }, [days])

  return (
    <section className="card analytics">
      <div className="page-head">
        <h3>Sales analytics</h3>
        <div className="chips">
          {RANGES.map((r) => (
            <button key={r} className={`chip ${days === r ? 'active' : ''}`} onClick={() => setDays(r)}>
              Last {r} days
            </button>
          ))}
        </div>
      </div>
      {error ? (
        <div className="alert alert-error">{error}</div>
      ) : !data ? (
        <Loader />
      ) : (
        <>
          <div className="analytics-kpis">
            <div>
              <span className="muted small">Revenue</span>
              <strong>{formatINR(data.revenue)}</strong>
            </div>
            <div>
              <span className="muted small">Units sold</span>
              <strong>{data.units}</strong>
            </div>
            <div>
              <span className="muted small">Orders</span>
              <strong>{data.orders}</strong>
            </div>
            <div>
              <span className="muted small">Avg. order value</span>
              <strong>{formatINR(data.orders ? Number(data.revenue) / data.orders : 0)}</strong>
            </div>
            <div>
              <span className="muted small">Customer rating</span>
              {data.review_count ? (
                <strong className="row" style={{ gap: 6 }}>
                  {data.average_rating.toFixed(1)} <Stars value={data.average_rating} />
                  <span className="muted small">({data.review_count})</span>
                </strong>
              ) : (
                <strong className="muted">—</strong>
              )}
            </div>
            <Link to="/seller/returns" className={data.pending_returns ? 'text-warning' : ''}>
              <span className="muted small">Pending returns</span>
              <strong>{data.pending_returns}</strong>
            </Link>
          </div>

          <SalesChart daily={data.daily} />

          <div className="analytics-grid">
            <div>
              <h4>Top products</h4>
              {data.top_products.length === 0 ? (
                <p className="muted small">No sales in this period yet.</p>
              ) : (
                <table className="table">
                  <thead>
                    <tr>
                      <th>Product</th>
                      <th className="right">Units</th>
                      <th className="right">Revenue</th>
                    </tr>
                  </thead>
                  <tbody>
                    {data.top_products.map((p) => (
                      <tr key={`${p.product_id}-${p.name}`}>
                        <td>{p.product_id ? <Link to={`/products/${p.product_id}`}>{p.name}</Link> : p.name}</td>
                        <td className="right">{p.units}</td>
                        <td className="right">{formatINR(p.revenue)}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              )}
            </div>
            <div>
              <h4>Low stock</h4>
              {data.low_stock.length === 0 ? (
                <p className="muted small">All active products are well stocked.</p>
              ) : (
                <ul className="low-stock">
                  {data.low_stock.map((p) => (
                    <li key={p.id}>
                      <Link to={`/seller/products/${p.id}/edit`}>{p.name}</Link>
                      <span className={p.stock === 0 ? 'text-error' : 'text-warning'}>{p.stock === 0 ? 'Out of stock' : `${p.stock} left`}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>
        </>
      )}
    </section>
  )
}
