import { Link } from 'react-router-dom'
import { formatMoney, imageUrl } from '../api'
import AddToBag from './AddToBag'

export default function ProductCard({ product, currency = 'AUD', variant = 'default' }) {
  const badge = product.onSale ? 'Sale' : product.badge
  const price = product.onSale
    ? (
      <>
        <s className="premium-product-price__was">{formatMoney(product.price, currency)}</s>
        <span>{formatMoney(product.salePrice, currency)}</span>
      </>
      )
    : formatMoney(product.price, currency)

  const detailTo = `/shop/${product.id}`
  const isPremium = variant === 'premium'
  // Exhaust / catalogue contain flags: keep full product composition (no crop)
  const isCollage = product.imageFit === 'contain' || product.category === 'exhaust'
  const fitClass = isCollage ? 'is-contain' : 'is-cover'

  if (isPremium) {
    return (
      <article className="product-card product-card--premium group">
        <div className={`premium-product-media${isCollage ? ' premium-product-media--collage' : ''}`}>
          <Link to={detailTo} className="premium-product-media__link" tabIndex={-1} aria-hidden="true">
            {badge ? <span className="mc-badge absolute top-3 left-3 z-10">{badge}</span> : null}
            <span className="premium-product-media__stage">
              <img
                src={imageUrl(product.image)}
                alt={product.imageAlt || product.name}
                className={fitClass}
                style={product.imagePosition ? { objectPosition: product.imagePosition } : undefined}
                loading="lazy"
                decoding="async"
                width="640"
                height="640"
              />
            </span>
          </Link>
        </div>

        <div className="premium-product-content">
          <div className="premium-product-copy">
            <div className="premium-product-category">{product.categoryLabel}</div>
            <h3 className="premium-product-title">
              <Link to={detailTo}>{product.name}</Link>
            </h3>
          </div>

          <div className="premium-product-bottom">
            <div className="premium-product-price">{price}</div>
            <div className="premium-product-actions">
              <AddToBag product={product} currency={currency} variant="icon" />
            <Link to={detailTo} className="premium-product-view">
              View
              <svg viewBox="0 0 16 16" width="16" height="16" fill="none" aria-hidden="true">
                <path d="M3 8h9M8.5 4.5 12 8l-3.5 3.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
              </svg>
            </Link>
            </div>
          </div>
        </div>
      </article>
    )
  }

  return (
    <article className="product-card group">
      <Link to={detailTo} className="block no-underline">
        <div className="product-card__media">
          {badge ? (
            <span className="mc-badge absolute top-3 left-3 z-10">
              {badge}
            </span>
          ) : null}
          <img
            src={imageUrl(product.image)}
            alt={product.imageAlt || product.name}
            className={`h-full w-full transition duration-700 ease-out group-hover:scale-[1.03] ${
              product.imageFit === 'contain' ? 'object-contain p-3' : 'object-cover'
            }`}
            style={product.imagePosition ? { objectPosition: product.imagePosition } : undefined}
            loading="lazy"
            decoding="async"
            width="640"
            height="640"
          />
        </div>
      </Link>
      <div className="product-card__body">
        <div className="product-card__cat">{product.categoryLabel}</div>
        <h3 className="product-card__title">
          <Link to={detailTo}>{product.name}</Link>
        </h3>
        <div className="product-card__meta">
          <span className="product-card__price">
            {product.onSale ? (
              <>
                <s className="mr-2 text-mc-muted">{formatMoney(product.price, currency)}</s>
                <span className="text-mc-accent">{formatMoney(product.salePrice, currency)}</span>
              </>
            ) : formatMoney(product.price, currency)}
          </span>
          <span className="product-card__actions">
            <AddToBag product={product} currency={currency} variant="icon" />
          <Link to={detailTo} className="product-card__link">
            View
            <svg viewBox="0 0 16 16" width="14" height="14" fill="none" aria-hidden="true">
              <path d="M3 8h9M8.5 4.5 12 8l-3.5 3.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
            </svg>
          </Link>
          </span>
        </div>
      </div>
    </article>
  )
}
