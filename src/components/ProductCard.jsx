import { Link } from 'react-router-dom'
import { formatMoney, imageUrl } from '../api'

export default function ProductCard({ product, currency = 'AUD' }) {
  const badge = product.onSale ? 'Sale' : product.badge
  const price = product.onSale
    ? (
      <>
        <s className="mr-2 text-mc-muted">{formatMoney(product.price, currency)}</s>
        <span className="text-mc-accent">{formatMoney(product.salePrice, currency)}</span>
      </>
      )
    : formatMoney(product.price, currency)

  const detailTo = `/shop/${product.id}`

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
          />
        </div>
      </Link>
      <div className="product-card__body">
        <div className="product-card__cat">{product.categoryLabel}</div>
        <h3 className="product-card__title">
          <Link to={detailTo}>{product.name}</Link>
        </h3>
        <div className="product-card__meta">
          <span className="product-card__price">{price}</span>
          <Link to={detailTo} className="product-card__link">
            View →
          </Link>
        </div>
      </div>
    </article>
  )
}
