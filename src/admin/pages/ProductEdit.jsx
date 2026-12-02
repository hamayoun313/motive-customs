import { useEffect, useState } from 'react'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { imageUrl } from '../../api'
import AdminPageShell from '../components/AdminPageShell'
import { adminApi } from '../api'

const empty = {
  name: '',
  category: 'lighting',
  summary: '',
  description: '',
  price: '',
  salePrice: '',
  imagePath: '',
  imageAlt: '',
  imageFit: 'cover',
  tallOnMobile: false,
  imagePosition: '',
  badge: '',
  variantsText: '',
  inquireUrl: '',
  inquireName: '',
  visible: true,
  featured: false,
  sortOrder: 0,
}

export default function AdminProductEdit() {
  const { slug } = useParams()
  const isNew = slug === 'new'
  const navigate = useNavigate()
  const [form, setForm] = useState(empty)
  const [categories, setCategories] = useState([])
  const [preview, setPreview] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  useEffect(() => {
    adminApi.categories().then(setCategories).catch(() => {})
    if (!isNew) {
      adminApi.product(slug)
        .then((p) => {
          setForm({
            name: p.name || '',
            category: p.category || 'lighting',
            summary: p.summary || '',
            description: p.description || '',
            price: p.price ?? '',
            salePrice: p.salePrice ?? '',
            imagePath: p.imagePath || p.image || '',
            imageAlt: p.imageAlt || '',
            imageFit: p.imageFit || 'cover',
            tallOnMobile: !!p.tallOnMobile,
            imagePosition: p.imagePosition || '',
            badge: p.badge || '',
            variantsText: (p.variants || []).join('\n'),
            inquireUrl: p.inquireUrl || '',
            inquireName: p.inquireName || '',
            visible: !!p.visible,
            featured: !!p.featured,
            sortOrder: p.sortOrder ?? 0,
          })
          setPreview(p.image || '')
        })
        .catch((e) => setError(e.message))
    }
  }, [slug, isNew])

  function set(key, value) {
    setForm((f) => ({ ...f, [key]: value }))
  }

  function payload() {
    const variants = form.variantsText
      .split('\n')
      .map((s) => s.trim())
      .filter(Boolean)
    return {
      name: form.name,
      category: form.category,
      summary: form.summary,
      description: form.description,
      price: form.price === '' ? null : form.price,
      salePrice: form.salePrice === '' ? null : form.salePrice,
      imagePath: form.imagePath,
      imageAlt: form.imageAlt,
      imageFit: form.imageFit,
      tallOnMobile: form.tallOnMobile,
      imagePosition: form.imagePosition,
      badge: form.badge,
      variants,
      inquireUrl: form.inquireUrl,
      inquireName: form.inquireName || form.name,
      visible: form.visible,
      featured: form.featured,
      sortOrder: Number(form.sortOrder) || 0,
    }
  }

  async function onSubmit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      if (isNew) {
        const created = await adminApi.createProduct(payload())
        navigate(`/admin/products/${created.id}`, { replace: true })
      } else {
        const updated = await adminApi.updateProduct(slug, payload())
        setPreview(updated.image || '')
      }
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  async function onUpload(e) {
    const file = e.target.files?.[0]
    if (!file || isNew) return
    setBusy(true)
    try {
      const updated = await adminApi.uploadProductImage(slug, file)
      setPreview(updated.image || '')
    } catch (err) {
      setError(err.message)
    } finally {
      setBusy(false)
    }
  }

  return (
    <AdminPageShell
      eyebrow="Catalogue"
      title={isNew ? 'Add product' : 'Edit product'}
      lead={isNew ? 'Create a new catalogue item for the shop.' : 'Update pricing, visibility and media for this product.'}
      actions={(
        <Link to="/admin/products" className="mc-btn mc-btn-ghost">Back to products</Link>
      )}
    >
      <div className="admin-crumb">
        <Link to="/admin/products">Products</Link>
        <span className="admin-crumb__sep">/</span>
        <span>{isNew ? 'New' : 'Edit'}</span>
      </div>

      <form onSubmit={onSubmit} className="admin-edit">
        <div className="admin-edit__main admin-form-panel">
          <label className="lux-form-field">
            <span>Name *</span>
            <input required value={form.name} onChange={(e) => set('name', e.target.value)} className="lux-form-input" />
          </label>
          <div className="lux-form__row">
            <label className="lux-form-field">
              <span>Category *</span>
              <select required value={form.category} onChange={(e) => set('category', e.target.value)} className="lux-form-input">
                {categories.map((c) => (
                  <option key={c.slug} value={c.slug}>{c.label}</option>
                ))}
              </select>
            </label>
            <label className="lux-form-field">
              <span>Badge</span>
              <input value={form.badge} onChange={(e) => set('badge', e.target.value)} className="lux-form-input" placeholder="New Arrival" />
            </label>
          </div>
          <div className="lux-form__row">
            <label className="lux-form-field">
              <span>Price AUD</span>
              <input type="number" step="0.01" min="0" value={form.price} onChange={(e) => set('price', e.target.value)} className="lux-form-input" placeholder="Blank = Request Price" />
            </label>
            <label className="lux-form-field">
              <span>Sale price</span>
              <input type="number" step="0.01" min="0" value={form.salePrice} onChange={(e) => set('salePrice', e.target.value)} className="lux-form-input" />
            </label>
          </div>
          <label className="lux-form-field">
            <span>Short summary</span>
            <textarea rows={3} value={form.summary} onChange={(e) => set('summary', e.target.value)} className="lux-form-input lux-form-input--area" />
          </label>
          <label className="lux-form-field">
            <span>Full description</span>
            <textarea rows={6} value={form.description} onChange={(e) => set('description', e.target.value)} className="lux-form-input lux-form-input--area" />
          </label>
          <label className="lux-form-field">
            <span>Variants (one per line)</span>
            <textarea rows={3} value={form.variantsText} onChange={(e) => set('variantsText', e.target.value)} className="lux-form-input lux-form-input--area" />
          </label>
          <label className="lux-form-field">
            <span>Image path</span>
            <input value={form.imagePath} onChange={(e) => set('imagePath', e.target.value)} className="lux-form-input" placeholder="images/stock/photo.jpg" />
          </label>
          <label className="lux-form-field">
            <span>Button link (optional)</span>
            <input value={form.inquireUrl} onChange={(e) => set('inquireUrl', e.target.value)} className="lux-form-input" placeholder="customise.html?upgrade=ambient" />
          </label>
          {error && <p className="admin-inline-error">{error}</p>}
          <div className="admin-form-actions">
            <button type="submit" disabled={busy} className="mc-btn mc-btn-primary disabled:opacity-60">
              {busy ? 'Saving…' : isNew ? 'Create product' : 'Save changes'}
            </button>
            <Link to="/admin/products" className="mc-btn mc-btn-ghost">Cancel</Link>
          </div>
        </div>

        <aside className="admin-edit__side">
          <div className="admin-side-card">
            <div className="admin-side-card__label">Photo</div>
            <img src={imageUrl(preview || form.imagePath)} alt="" />
            {!isNew && (
              <input type="file" accept="image/*" onChange={onUpload} className="admin-file-input" />
            )}
            {isNew && <p className="admin-side-card__hint">Save the product first, then upload a photo.</p>}
          </div>
          <div className="admin-side-card">
            <label className="admin-check">
              <input type="checkbox" checked={form.visible} onChange={(e) => set('visible', e.target.checked)} />
              Show on website
            </label>
            <label className="admin-check">
              <input type="checkbox" checked={form.featured} onChange={(e) => set('featured', e.target.checked)} />
              Feature on home
            </label>
            <label className="admin-check">
              <input type="checkbox" checked={form.tallOnMobile} onChange={(e) => set('tallOnMobile', e.target.checked)} />
              Tall photo on phones
            </label>
            <label className="lux-form-field">
              <span>Sort order</span>
              <input type="number" value={form.sortOrder} onChange={(e) => set('sortOrder', e.target.value)} className="lux-form-input" />
            </label>
          </div>
        </aside>
      </form>
    </AdminPageShell>
  )
}
