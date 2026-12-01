import { useEffect, useMemo, useState } from 'react'
import { fetchCatalogue } from '../api'
import PageShell from '../components/PageShell'
import ProductCard from '../components/ProductCard'

const FILTERS = [
  { id: 'all', label: 'All' },
  { id: 'lighting', label: 'Lighting' },
  { id: 'wraps', label: 'Decals' },
  { id: 'calipers', label: 'Calipers' },
  { id: 'body-kits', label: 'Body Kits' },
  { id: 'exhaust', label: 'Exhaust' },
]

export default function Shop() {
  const [products, setProducts] = useState([])
  const [currency, setCurrency] = useState('AUD')
  const [filter, setFilter] = useState('all')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    fetchCatalogue()
      .then((data) => {
        setProducts(data.products || [])
        setCurrency(data.settings?.currency || 'AUD')
        setError('')
      })
      .catch((err) => setError(err.message || 'Could not load products'))
      .finally(() => setLoading(false))
  }, [])

  const visible = useMemo(
    () => (filter === 'all' ? products : products.filter((p) => p.category === filter)),
    [products, filter],
  )

  return (
    <PageShell
      crumb="Shop"
      eyebrow="Shop"
      title="Parts, lighting & graphics — sourced and tested by our build team."
      lead="Every part is supplied and installed by our team. Ambient lighting and body kits are available for any make or model."
    >
      <section className="lux-section">
        <div className="page-wrap">
          <div className="mc-shell lux-section__shell">
            <div className="lux-filters">
              {FILTERS.map((f) => (
                <button
                  key={f.id}
                  type="button"
                  onClick={() => setFilter(f.id)}
                  className={`mc-chip shrink-0 ${filter === f.id ? 'is-active' : ''}`}
                >
                  {f.label}
                </button>
              ))}
            </div>

            {loading && <p className="mt-6 text-mc-muted">Loading catalogue…</p>}
            {error && (
              <p className="lux-alert mt-6">
                {error} — start Django so `/api` is available.
              </p>
            )}
            {!loading && !error && (
              <div className="lux-product-grid">
                {visible.map((p) => (
                  <ProductCard key={p.id} product={p} currency={currency} />
                ))}
              </div>
            )}
            {!loading && !error && visible.length === 0 && (
              <p className="mt-6 text-mc-muted">No products in this category.</p>
            )}
          </div>
        </div>
      </section>
    </PageShell>
  )
}
