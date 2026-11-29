import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { api } from '../../api/client'
import Loader from '../../components/Loader'
import ProductImage from '../../components/ProductImage'
import { useToast } from '../../context/ToastContext'

const EMPTY = { name: '', description: '', category: '', price: '', stock: '', image_url: '' }

export default function ProductForm() {
  const { id } = useParams()
  const isEdit = Boolean(id)
  const navigate = useNavigate()
  const toast = useToast()
  const [form, setForm] = useState(EMPTY)
  const [categories, setCategories] = useState([])
  const [loading, setLoading] = useState(isEdit)
  const [saving, setSaving] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [error, setError] = useState('')

  useEffect(() => {
    api.categories().then(setCategories).catch(() => {})
    if (isEdit) {
      api
        .sellerProduct(id)
        .then((p) =>
          setForm({
            name: p.name,
            description: p.description,
            category: p.category,
            price: String(p.price),
            stock: String(p.stock),
            image_url: p.image_url || '',
          }),
        )
        .catch((e) => setError(e.message))
        .finally(() => setLoading(false))
    }
  }, [id, isEdit])

  const set = (k) => (e) => setForm({ ...form, [k]: e.target.value })

  const upload = async (e) => {
    const file = e.target.files?.[0]
    e.target.value = ''
    if (!file) return
    if (file.size > 5 * 1024 * 1024) {
      toast.error('Image must be smaller than 5 MB')
      return
    }
    setUploading(true)
    try {
      const { url } = await api.uploadImage(file)
      setForm((f) => ({ ...f, image_url: url }))
      toast.success('Image uploaded')
    } catch (err) {
      toast.error(err.message)
    } finally {
      setUploading(false)
    }
  }

  const submit = async (e) => {
    e.preventDefault()
    setError('')
    setSaving(true)
    const body = {
      name: form.name.trim(),
      description: form.description.trim(),
      category: form.category,
      price: Number(form.price),
      stock: Number(form.stock),
      image_url: form.image_url.trim() || null,
    }
    try {
      if (isEdit) await api.updateProduct(id, body)
      else await api.createProduct(body)
      toast.success(isEdit ? 'Product updated' : 'Product published to store')
      navigate('/seller/products')
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  if (loading) return <Loader />

  return (
    <div>
      <Link to="/seller/products" className="muted">
        ← My products
      </Link>
      <h1>{isEdit ? 'Edit product' : 'Add a new product'}</h1>
      <form className="card product-form" onSubmit={submit} onInvalidCapture={() => setError('')}>
        {error && <div className="alert alert-error">{error}</div>}
        <div className="form-grid">
          <div>
            <label>
              Product name
              <input required minLength={2} maxLength={200} value={form.name} onChange={set('name')} />
            </label>
            <label>
              Category
              <select required value={form.category} onChange={set('category')}>
                <option value="" disabled>
                  Select category
                </option>
                {categories.map((c) => (
                  <option key={c} value={c}>
                    {c}
                  </option>
                ))}
              </select>
            </label>
            <div className="row">
              <label>
                Price (₹)
                <input type="number" required min="1" step="0.01" max="9999999999" value={form.price} onChange={set('price')} />
              </label>
              <label>
                Stock (units)
                <input type="number" required min="0" step="1" max="100000" value={form.stock} onChange={set('stock')} />
              </label>
            </div>
            <label>
              Description
              <textarea rows={6} maxLength={5000} value={form.description} onChange={set('description')} placeholder="Describe features, size, material, warranty..." />
            </label>
          </div>
          <div>
            <span className="label-text">Product image</span>
            <ProductImage src={form.image_url} name={form.name || 'Product'} className="preview" />
            <label className="btn btn-ghost btn-block file-btn">
              {uploading ? 'Uploading...' : 'Upload image'}
              <input type="file" accept="image/png,image/jpeg,image/gif,image/webp" onChange={upload} disabled={uploading} hidden />
            </label>
            <label>
              or image URL
              <input type="url" maxLength={500} placeholder="https://..." value={form.image_url.startsWith('/uploads/') ? '' : form.image_url} onChange={set('image_url')} />
            </label>
            {form.image_url && (
              <button type="button" className="link-btn danger" onClick={() => setForm({ ...form, image_url: '' })}>
                Remove image
              </button>
            )}
          </div>
        </div>
        <div className="form-actions">
          <Link to="/seller/products" className="btn btn-ghost">
            Cancel
          </Link>
          <button className="btn btn-primary" disabled={saving || uploading}>
            {saving ? 'Saving...' : isEdit ? 'Save changes' : 'Publish product'}
          </button>
        </div>
      </form>
    </div>
  )
}
