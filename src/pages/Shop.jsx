import { useEffect, useMemo, useState } from 'react'
import { fetchCatalogue } from '../api'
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
    <div className="shop-page">
      <section className="shop-hero">
        <div className="page-wrap">
          <div className="shop-hero__shell">
            <div className="shop-hero__inner mc-lux-readability hero-enter">
              <p className="shop-hero__eyebrow hero-enter__item" style={{ '--hero-delay': '0ms' }}>Shop</p>
              <h1 className="shop-hero__title hero-enter__item" style={{ '--hero-delay': '60ms' }}>
                Parts, lighting &amp; graphics — sourced and tested by our build team.
              </h1>
              <p className="shop-hero__lead hero-enter__item" style={{ '--hero-delay': '120ms' }}>
                Every part is supplied and installed by our team. Ambient lighting and body kits are available for any make or model.
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="shop-catalogue">
        <div className="page-wrap">
          <div className="shop-filters" role="tablist" aria-label="Product categories">
            {FILTERS.map((f) => (
              <button
                key={f.id}
                type="button"
                role="tab"
                aria-selected={filter === f.id}
                onClick={() => setFilter(f.id)}
                className={`shop-filters__chip${filter === f.id ? ' is-active' : ''}`}
              >
                {f.label}
              </button>
            ))}
          </div>

          {loading && <p className="shop-catalogue__status">Loading catalogue…</p>}
          {error && (
            <p className="shop-catalogue__alert">
              {error} — start Django so `/api` is available.
            </p>
          )}
          {!loading && !error && (
            <div className="shop-grid">
              {visible.map((p) => (
                <ProductCard key={p.id} product={p} currency={currency} variant="premium" />
              ))}
            </div>
          )}
          {!loading && !error && visible.length === 0 && (
            <p className="shop-catalogue__status">No products in this category.</p>
          )}
        </div>
      </section>
    </div>
  )
}
