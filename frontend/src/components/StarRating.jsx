export function Stars({ value = 0, size = 'sm' }) {
  const pct = Math.max(0, Math.min(100, (Number(value) / 5) * 100))
  return (
    <span className={`stars stars-${size}`} role="img" aria-label={`${Number(value).toFixed(1)} out of 5 stars`}>
      <span className="stars-bg">★★★★★</span>
      <span className="stars-fill" style={{ width: `${pct}%` }}>★★★★★</span>
    </span>
  )
}

export function RatingSummary({ avg, count }) {
  if (!count) return <span className="muted small">No ratings yet</span>
  return (
    <span className="rating-summary">
      <span className="rating-pill">{Number(avg).toFixed(1)} ★</span>
      <span className="muted small">({count} {count === 1 ? 'rating' : 'ratings'})</span>
    </span>
  )
}

export function StarInput({ value, onChange, disabled }) {
  return (
    <div className="star-input" role="radiogroup" aria-label="Your rating">
      {[1, 2, 3, 4, 5].map((n) => (
        <button
          key={n}
          type="button"
          role="radio"
          aria-checked={value === n}
          aria-label={`${n} star${n > 1 ? 's' : ''}`}
          className={n <= value ? 'on' : ''}
          disabled={disabled}
          onClick={() => onChange(n)}
        >
          ★
        </button>
      ))}
    </div>
  )
}
