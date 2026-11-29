export default function Pager({ page, pages, total, onChange }) {
  if (pages <= 1) return <p className="muted small center">{total} result{total === 1 ? '' : 's'}</p>
  return (
    <div className="pagination">
      <button className="btn btn-ghost btn-sm" disabled={page <= 1} onClick={() => onChange(page - 1)}>
        ← Prev
      </button>
      <span className="muted small">
        Page {page} of {pages} · {total} results
      </span>
      <button className="btn btn-ghost btn-sm" disabled={page >= pages} onClick={() => onChange(page + 1)}>
        Next →
      </button>
    </div>
  )
}
