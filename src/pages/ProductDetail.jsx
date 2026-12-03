import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { fetchCatalogue, fetchProduct, formatMoney, imageUrl } from '../api'
import { payableAmount } from '../cart/CartContext'
import AddToBag from '../components/AddToBag'

export default function ProductDetail() {
  const { slug } = useParams()
  const [product, setProduct] = useState(null)
  const [currency, setCurrency] = useState('AUD')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)
  const [quantity, setQuantity] = useState(1)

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
    setQuantity(1)
  }, [slug])

  const customiseTo = product?.inquireUrl
    ? `/${product.inquireUrl.replace(/\.html/, '').replace(/^\//, '')}`
    : null
  const quoteTo = `/quote?product=${encodeURIComponent(product?.inquireName || product?.name || '')}`
  const ctaTo = customiseTo || quoteTo

  const price = product?.onSale
    ? (
      <>
        <s className="product-detail__price-was">{formatMoney(product.price, currency)}</s>
        <span>{formatMoney(product.salePrice, currency)}</span>
      </>
      )
    : formatMoney(product?.price, currency)

  const fitContain = product?.imageFit === 'contain' || product?.category === 'exhaust'
  const canBuy = product ? payableAmount(product) != null : false

  return (
    <div className="product-detail-page">
      <section className="product-detail-hero">
        <div className="page-wrap">
          <div className="product-detail-hero__shell">
            <div className="product-detail-hero__inner mc-lux-readability">
              <div className="product-detail-hero__crumb">
                <Link to="/">Home</Link>
                <span>/</span>
                <Link to="/shop">Shop</Link>
                <span>/</span>
                <span>{product?.name || (loading ? 'Loading…' : 'Product')}</span>
              </div>
              <p className="product-detail-hero__eyebrow">
                {product?.categoryLabel || 'Shop'}
              </p>
              <h1 className="product-detail-hero__title">
                {product?.name || (loading ? 'Loading…' : 'Product')}
              </h1>
              <p className="product-detail-hero__lead">
                {product?.summary || 'Product details from the Motive Customs catalogue.'}
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="product-detail-main">
        <div className="page-wrap">
          {loading && (
            <div className="product-detail-status">
              <p>Loading product…</p>
            </div>
          )}
          {error && (
            <div className="product-detail-status">
              <p className="product-detail-status__alert">{error}</p>
              <Link to="/shop" className="mc-btn mc-btn-ghost">Back to Shop</Link>
            </div>
          )}
          {!loading && !error && product && (
            <article className="product-detail">
              <div className={`product-detail__media${fitContain ? ' is-contain' : ''}`}>
                {(product.onSale || product.badge) && (
                  <span className="mc-badge product-detail__badge">
                    {product.onSale ? 'Sale' : product.badge}
                  </span>
                )}
                <img
                  src={imageUrl(product.image)}
                  alt={product.imageAlt || product.name}
                  className={fitContain ? 'is-contain' : 'is-cover'}
                  style={product.imagePosition ? { objectPosition: product.imagePosition } : undefined}
                  loading="eager"
                  decoding="async"
                  width="960"
                  height="960"
                />
              </div>
              <div className="product-detail__copy">
                <p className="product-detail__category">{product.categoryLabel}</p>
                <div className="product-detail__price">{price}</div>
                <p className="product-detail__desc">
                  {product.description || product.summary}
                </p>
                {Array.isArray(product.variants) && product.variants.length > 0 && (
                  <ul className="product-detail__variants">
                    {product.variants.map((v) => (
                      <li key={v}>{v}</li>
                    ))}
                  </ul>
                )}
                {canBuy && (
                  <div className="bag-qty">
                    <span>Quantity</span>
                    <div>
                      <button type="button" onClick={() => setQuantity((n) => Math.max(1, n - 1))} aria-label="Decrease quantity" disabled={quantity <= 1}>−</button>
                      <span>{quantity}</span>
                      <button type="button" onClick={() => setQuantity((n) => Math.min(9, n + 1))} aria-label="Increase quantity" disabled={quantity >= 9}>+</button>
                    </div>
                  </div>
                )}
                <div className="product-detail__actions">
                  {canBuy && (
                    <AddToBag product={product} currency={currency} quantity={quantity} />
                  )}
                  <Link to={ctaTo} className={`mc-btn ${canBuy ? 'mc-btn-ghost' : 'mc-btn-primary'}`}>
                    {customiseTo ? 'Customise / Enquire' : 'Request Quote'}
                  </Link>
                  <Link to="/shop" className="mc-btn mc-btn-ghost">Back to Shop</Link>
                </div>
              </div>
            </article>
          )}
        </div>
      </section>
    </div>
  )
}
