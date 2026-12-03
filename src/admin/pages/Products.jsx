import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { formatMoney, imageUrl } from '../../api'
import AdminPageShell from '../components/AdminPageShell'
import { adminApi } from '../api'

function ActionIcon({ children }) {
  return (
    <svg viewBox="0 0 20 20" width="18" height="18" fill="none" aria-hidden="true">
      {children}
    </svg>
  )
}

function EyeIcon({ off = false }) {
  return (
    <ActionIcon>
      <path d="M2.2 10s2.7-4.4 7.8-4.4 7.8 4.4 7.8 4.4-2.7 4.4-7.8 4.4S2.2 10 2.2 10Z" stroke="currentColor" strokeWidth="1.6" strokeLinejoin="round" />
      <circle cx="10" cy="10" r="2.1" stroke="currentColor" strokeWidth="1.6" />
      {off ? <path d="M4 16 16 4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" /> : null}
    </ActionIcon>
  )
}

function StarIcon({ filled = false }) {
  return (
    <ActionIcon>
      <path
        d="M10 2.4 12.05 6.7l4.7.5-3.55 3.2.95 4.65L10 12.9l-4.15 2.15.95-4.65L3.25 7.2l4.7-.5L10 2.4Z"
        stroke="currentColor"
        strokeWidth="1.6"
        strokeLinejoin="round"
        fill={filled ? 'currentColor' : 'none'}
      />
    </ActionIcon>
  )
}

function PencilIcon() {
  return (
    <ActionIcon>
      <path d="M11.4 3.4 16.6 8.6M3.2 16.8l.5-3.3L13.2 4a1.3 1.3 0 0 1 1.8 0l1 1a1.3 1.3 0 0 1 0 1.8L6.5 16.3l-3.3.5Z" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </ActionIcon>
  )
}

function TrashIcon() {
  return (
    <ActionIcon>
      <path d="M4.2 6.2h11.6M7.4 6.2V4.6h5.2v1.6M6.4 6.2l.6 9.2h6l.6-9.2" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </ActionIcon>
  )
}

function PriceCell({ product }) {
  if (product.price == null || product.price === '') {
    return <span className="admin-row__price-request">Request Price</span>
  }
  if (product.onSale) {
    return (
      <span className="admin-row__price">
        <s>{formatMoney(product.price)}</s>
        <strong>{formatMoney(product.salePrice)}</strong>
      </span>
    )
  }
  return <span className="admin-row__price">{formatMoney(product.price)}</span>
}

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
          <span className="admin-table-head__actions">Actions</span>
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
              <div className="admin-row__cell admin-row__cell--price"><PriceCell product={p} /></div>
              <div className="admin-row__status">
                <span className={`admin-status ${p.visible ? 'is-success' : 'is-muted'}`}>
                  {p.visible ? 'Visible' : 'Hidden'}
                </span>
                {p.featured && <span className="admin-status is-info">Featured</span>}
              </div>
              <div className="admin-row__actions admin-row__actions--icons">
                <button
                  type="button"
                  onClick={() => toggle('visible', p)}
                  className="admin-icon-btn"
                  aria-label={p.visible ? `Hide ${p.name}` : `Show ${p.name}`}
                  title={p.visible ? 'Hide' : 'Show'}
                >
                  <EyeIcon off={p.visible} />
                </button>
                <button
                  type="button"
                  onClick={() => toggle('featured', p)}
                  className={`admin-icon-btn${p.featured ? ' is-active' : ''}`}
                  aria-label={p.featured ? `Unfeature ${p.name}` : `Feature ${p.name}`}
                  title={p.featured ? 'Unfeature' : 'Feature'}
                >
                  <StarIcon filled={p.featured} />
                </button>
                <Link
                  to={`/admin/products/${p.id}`}
                  className="admin-icon-btn"
                  aria-label={`Edit ${p.name}`}
                  title="Edit"
                >
                  <PencilIcon />
                </Link>
                <button
                  type="button"
                  onClick={() => remove(p)}
                  className="admin-icon-btn is-danger"
                  aria-label={`Delete ${p.name}`}
                  title="Delete"
                >
                  <TrashIcon />
                </button>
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
