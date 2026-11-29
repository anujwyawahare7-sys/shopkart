import { useCallback, useEffect, useRef, useState } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { api } from '../api/client'
import { useAuth } from '../context/AuthContext'
import { useToast } from '../context/ToastContext'
import { formatDate } from '../utils/format'
import { StarInput, Stars } from './StarRating'

function ReviewForm({ productId, existing, onSaved, onCancel }) {
  const toast = useToast()
  const [rating, setRating] = useState(existing?.rating || 0)
  const [title, setTitle] = useState(existing?.title || '')
  const [comment, setComment] = useState(existing?.comment || '')
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  const submit = async (e) => {
    e.preventDefault()
    if (!rating) {
      setError('Please choose a star rating')
      return
    }
    setBusy(true)
    setError('')
    try {
      await api.saveReview(productId, { rating, title: title || null, comment: comment || null })
      toast.success(existing ? 'Your review was updated' : 'Thanks for your review!')
      onSaved()
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="review-form" onSubmit={submit}>
      <h3>{existing ? 'Edit your review' : 'Write a review'}</h3>
      <StarInput value={rating} onChange={setRating} disabled={busy} />
      <label>
        Title (optional)
        <input value={title} maxLength={120} onChange={(e) => setTitle(e.target.value)} placeholder="Sum it up in a few words" />
      </label>
      <label>
        Review (optional)
        <textarea value={comment} maxLength={2000} rows={4} onChange={(e) => setComment(e.target.value)} placeholder="What did you like or dislike?" />
      </label>
      {error && <div className="alert alert-error">{error}</div>}
      <div className="row-actions">
        <button className="btn btn-primary" disabled={busy}>
          {busy ? 'Saving...' : existing ? 'Update review' : 'Submit review'}
        </button>
        {onCancel && (
          <button type="button" className="btn btn-ghost" onClick={onCancel} disabled={busy}>
            Cancel
          </button>
        )}
      </div>
    </form>
  )
}

export default function ProductReviews({ productId, onRatingChange }) {
  const { user } = useAuth()
  const toast = useToast()
  const [data, setData] = useState(null)
  const [page, setPage] = useState(1)
  const [mine, setMine] = useState(null)
  const [editing, setEditing] = useState(false)
  const isCustomer = user?.role === 'customer'
  const { hash } = useLocation()
  const sectionRef = useRef(null)
  const loaded = Boolean(data)

  useEffect(() => {
    if (loaded && hash === '#reviews') sectionRef.current?.scrollIntoView({ behavior: 'smooth', block: 'start' })
  }, [loaded, hash])

  const load = useCallback(
    async (p = 1) => {
      try {
        const res = await api.reviews(productId, { page: p })
        setData(res)
        setPage(p)
      } catch {
        setData({ items: [], total: 0, page: 1, pages: 1, average: 0, count: 0, distribution: {} })
      }
    },
    [productId],
  )

  const loadMine = useCallback(async () => {
    if (!isCustomer) {
      setMine(null)
      return
    }
    try {
      setMine(await api.myReview(productId))
    } catch {
      setMine(null)
    }
  }, [productId, isCustomer])

  useEffect(() => {
    load(1)
    loadMine()
  }, [load, loadMine])

  const refreshAll = async () => {
    setEditing(false)
    await Promise.all([load(1), loadMine()])
    onRatingChange?.()
  }

  const remove = async () => {
    if (!window.confirm('Delete your review?')) return
    try {
      await api.deleteReview(productId)
      toast.success('Your review was deleted')
      refreshAll()
    } catch (err) {
      toast.error(err.message)
    }
  }

  if (!data) return null
  const maxBar = Math.max(1, ...Object.values(data.distribution || {}))

  return (
    <section className="card reviews" id="reviews" ref={sectionRef}>
      <h2>Ratings &amp; reviews</h2>
      <div className="reviews-layout">
        <div className="reviews-summary">
          {data.count ? (
            <>
              <div className="big-rating">
                {data.average.toFixed(1)} <span>★</span>
              </div>
              <div className="muted small">
                {data.count} {data.count === 1 ? 'rating' : 'ratings'}
              </div>
              <div className="dist">
                {[5, 4, 3, 2, 1].map((star) => {
                  const n = data.distribution?.[star] || 0
                  return (
                    <div className="dist-row" key={star}>
                      <span>{star} ★</span>
                      <div className="dist-bar">
                        <div className={`dist-fill star-${star}`} style={{ width: `${(n / maxBar) * 100}%` }} />
                      </div>
                      <span className="muted small">{n}</span>
                    </div>
                  )
                })}
              </div>
            </>
          ) : (
            <p className="muted">No reviews yet.</p>
          )}

          {isCustomer && mine && (mine.review && !editing ? (
            <div className="my-review-actions">
              <p className="small">You rated this {mine.review.rating} ★</p>
              <div className="row-actions">
                <button className="btn btn-ghost btn-sm" onClick={() => setEditing(true)}>
                  Edit review
                </button>
                <button className="link-btn danger small" onClick={remove}>
                  Delete
                </button>
              </div>
            </div>
          ) : !mine.can_review ? (
            <p className="muted small">Only customers who received this product can review it.</p>
          ) : null)}
          {!user && (
            <p className="small">
              <Link to="/login" state={{ from: `/products/${productId}` }}>
                Log in
              </Link>{' '}
              to review products you have purchased.
            </p>
          )}
        </div>

        <div className="reviews-list">
          {isCustomer && mine?.can_review && (!mine.review || editing) && (
            <ReviewForm
              key={mine.review?.updated_at || 'new'}
              productId={productId}
              existing={mine.review}
              onSaved={refreshAll}
              onCancel={mine.review ? () => setEditing(false) : null}
            />
          )}
          {data.items.map((r) => (
            <article className="review" key={r.id}>
              <div className="review-head">
                <Stars value={r.rating} />
                {r.title && <strong>{r.title}</strong>}
              </div>
              {r.comment && <p>{r.comment}</p>}
              <div className="muted small">
                {r.reviewer_name} · <span className="verified">Verified purchase</span> · {formatDate(r.updated_at)}
              </div>
            </article>
          ))}
          {data.pages > 1 && (
            <div className="pagination">
              <button className="btn btn-ghost btn-sm" disabled={page <= 1} onClick={() => load(page - 1)}>
                Previous
              </button>
              <span className="muted small">
                Page {page} of {data.pages}
              </span>
              <button className="btn btn-ghost btn-sm" disabled={page >= data.pages} onClick={() => load(page + 1)}>
                Next
              </button>
            </div>
          )}
        </div>
      </div>
    </section>
  )
}
