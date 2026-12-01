import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { fetchCatalogue, fetchProduct, formatMoney, imageUrl } from '../api'
import PageShell from '../components/PageShell'

export default function ProductDetail() {
  const { slug } = useParams()
  const [product, setProduct] = useState(null)
  const [currency, setCurrency] = useState('AUD')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    setLoading(true)
    setError('')
    Promise.all([
      fetchProduct(slug),
      fetchCatalogue().catch(() => null),
    ])
      .then(([p, catalogue]) => {
        setProduct(p)
        if (catalogue?.settings?.currency) setCurrency(catalogue.settings.currency)
      })
      .catch((err) => setError(err.message || 'Product not found'))
      .finally(() => setLoading(false))
  }, [slug])

  const customiseTo = product?.inquireUrl
    ? `/${product.inquireUrl.replace(/\.html/, '').replace(/^\//, '')}`
    : null
  const quoteTo = `/quote?product=${encodeURIComponent(product?.inquireName || product?.name || '')}`
  const ctaTo = customiseTo || quoteTo

  const price = product?.onSale
    ? (
      <>
        <s className="mr-2 text-mc-muted">{formatMoney(product.price, currency)}</s>
        <span className="text-mc-accent">{formatMoney(product.salePrice, currency)}</span>
      </>
      )
    : formatMoney(product?.price, currency)

  return (
    <PageShell
      crumb="Shop"
      eyebrow={product?.categoryLabel || 'Shop'}
      title={product?.name || (loading ? 'Loading…' : 'Product')}
      lead={product?.summary || 'Product details from the Motive Customs catalogue.'}
    >
      <section className="lux-section">
        <div className="page-wrap">
          {loading && (
            <div className="mc-shell lux-section__shell">
              <p className="text-mc-muted">Loading product…</p>
            </div>
          )}
          {error && (
            <div className="mc-shell lux-section__shell">
              <p className="lux-alert">{error}</p>
              <Link to="/shop" className="mc-btn mc-btn-ghost mt-4">Back to Shop</Link>
            </div>
          )}
          {!loading && !error && product && (
            <div className="mc-shell lux-split product-detail">
              <div className="lux-split__media mc-media product-detail__media">
                {(product.onSale || product.badge) && (
                  <span className="mc-badge product-detail__badge">
                    {product.onSale ? 'Sale' : product.badge}
                  </span>
                )}
                <img
                  src={imageUrl(product.image)}
                  alt={product.imageAlt || product.name}
                  className={product.imageFit === 'contain' ? 'object-contain p-4' : 'object-cover'}
                  style={product.imagePosition ? { objectPosition: product.imagePosition } : undefined}
                />
              </div>
              <div className="lux-split__copy mc-inset-panel">
                <p className="eyebrow">{product.categoryLabel}</p>
                <h2>{product.name}</h2>
                <div className="product-detail__price">{price}</div>
                <p>{product.description || product.summary}</p>
                {Array.isArray(product.variants) && product.variants.length > 0 && (
                  <ul className="product-detail__variants">
                    {product.variants.map((v) => (
                      <li key={v}>{v}</li>
                    ))}
                  </ul>
                )}
                <div className="product-detail__actions">
                  <Link to={ctaTo} className="mc-btn mc-btn-primary">
                    {customiseTo ? 'Customise / Enquire' : 'Request Quote'}
                  </Link>
                  <Link to="/shop" className="mc-btn mc-btn-ghost">Back to Shop</Link>
                </div>
              </div>
            </div>
          )}
        </div>
      </section>
    </PageShell>
  )
}
