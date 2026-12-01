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
        <Link to="/manage/products/new" className="mc-btn mc-btn-primary">
          + Add product
        </Link>
      )}
    >
      <div className="mc-shell lux-section__shell">
        <div className="admin-toolbar" style={{ marginTop: 0 }}>
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            placeholder="Search…"
            className="mc-input max-w-xs"
          />
          <select value={category} onChange={(e) => setCategory(e.target.value)} className="mc-input max-w-[220px]">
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

      {error && <p className="mt-4 text-mc-danger">{error}</p>}

      <div className="admin-list">
        {products.map((p) => (
          <div key={p.id} className="mc-shell admin-row">
            <img src={imageUrl(p.image)} alt="" className="admin-row__thumb" />
            <div className="min-w-0">
              <div className="admin-row__title">{p.name}</div>
              <div className="admin-row__meta">
                <span>{p.categoryLabel}</span>
                <span>{formatMoney(p.price)}</span>
                {!p.visible && <span className="text-mc-accent">Hidden</span>}
                {p.featured && <span className="text-mc-accent">Featured</span>}
                {p.badge && <span>{p.badge}</span>}
              </div>
            </div>
            <div className="admin-row__actions">
              <button type="button" onClick={() => toggle('visible', p)} className="admin-mini-btn">
                {p.visible ? 'Hide' : 'Show'}
              </button>
              <button type="button" onClick={() => toggle('featured', p)} className="admin-mini-btn">
                {p.featured ? 'Unfeature' : 'Feature'}
              </button>
              <Link to={`/manage/products/${p.id}`} className="admin-mini-btn">Edit</Link>
              <button type="button" onClick={() => remove(p)} className="admin-mini-btn is-danger">Delete</button>
            </div>
          </div>
        ))}
        {!busy && products.length === 0 && (
          <div className="mc-shell admin-panel">
            <p className="text-mc-muted">No products match.</p>
          </div>
        )}
      </div>
    </AdminPageShell>
  )
}
