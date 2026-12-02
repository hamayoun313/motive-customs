import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { formatMoney, imageUrl } from '../../api'
import AdminPageShell from '../components/AdminPageShell'
import { adminApi } from '../api'

export default function AdminProducts() {
  const [products, setProducts] = useState([])
  const [categories, setCategories] = useState([])
  const [q, setQ] = useState('')
  const [category, setCategory] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  async function load() {
    setBusy(true)
    setError('')
    try {
      const [list, cats] = await Promise.all([
        adminApi.products({ ...(q ? { q } : {}), ...(category ? { category } : {}) }),
        adminApi.categories(),
      ])
      setProducts(list)
      setCategories(cats)
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  useEffect(() => { load() }, [])

  async function toggle(field, product) {
    await adminApi.updateProduct(product.id, { [field]: !product[field] })
    load()
  }

  async function remove(product) {
    if (!confirm(`Delete “${product.name}”?`)) return
    await adminApi.deleteProduct(product.id)
    load()
  }

  return (
    <AdminPageShell
      eyebrow="Catalogue"
      title="Products"
      lead="Edit catalogue shown on the shop and homepage."
      actions={(
        <Link to="/admin/products/new" className="mc-btn mc-btn-primary">
          + Add product
        </Link>
      )}
    >
      <div className="admin-toolbar-panel">
        <div className="admin-toolbar">
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search…"
            className="lux-form-input admin-toolbar__search"
          />
          <select
            value={category}
            onChange={(e) => setCategory(e.target.value)}
            className="lux-form-input admin-toolbar__select"
          >
            <option value="">All categories</option>
            {categories.map((c) => (
              <option key={c.slug} value={c.slug}>{c.label}</option>
            ))}
          </select>
          <button type="button" onClick={load} className="mc-btn mc-btn-ghost">
            {busy ? '…' : 'Filter'}
          </button>
        </div>
      </div>

      {error && <p className="admin-inline-error">{error}</p>}

      <div className="admin-table-surface">
        <div className="admin-table-head" role="row">
          <span>Product</span>
          <span>Category</span>
          <span>Price</span>
          <span>Status</span>
          <span>Actions</span>
        </div>
        <div className="admin-list">
          {products.map((p) => (
            <div key={p.id} className="admin-row" role="row">
              <div className="admin-row__product">
                <img
                  src={imageUrl(p.image)}
                  alt=""
                  className={`admin-row__thumb${p.imageFit === 'contain' ? ' is-contain' : ''}`}
                />
                <div className="min-w-0">
                  <div className="admin-row__title" title={p.name}>{p.name}</div>
                  {p.badge && <div className="admin-row__badge-text">{p.badge}</div>}
                </div>
              </div>
              <div className="admin-row__cell">{p.categoryLabel}</div>
              <div className="admin-row__cell">{formatMoney(p.price)}</div>
              <div className="admin-row__status">
                <span className={`admin-status ${p.visible ? 'is-success' : 'is-muted'}`}>
                  {p.visible ? 'Visible' : 'Hidden'}
                </span>
                {p.featured && <span className="admin-status is-info">Featured</span>}
              </div>
              <div className="admin-row__actions">
                <button type="button" onClick={() => toggle('visible', p)} className="admin-mini-btn">
                  {p.visible ? 'Hide' : 'Show'}
                </button>
                <button type="button" onClick={() => toggle('featured', p)} className="admin-mini-btn">
                  {p.featured ? 'Unfeature' : 'Feature'}
                </button>
                <Link to={`/admin/products/${p.id}`} className="admin-mini-btn">Edit</Link>
                <button type="button" onClick={() => remove(p)} className="admin-mini-btn is-danger">Delete</button>
              </div>
            </div>
          ))}
          {!busy && products.length === 0 && (
            <div className="admin-panel admin-state">
              <p>No products match.</p>
            </div>
          )}
        </div>
      </div>
    </AdminPageShell>
  )
}
