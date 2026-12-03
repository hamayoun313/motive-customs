import { useState } from 'react'
import { payableAmount, useCart } from '../cart/CartContext'

function BagIcon() {
  return (
    <svg viewBox="0 0 20 20" width="16" height="16" fill="none" aria-hidden="true">
      <path d="M5.2 7.2h9.6l-.7 8.2H5.9L5.2 7.2Z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
      <path d="M7.4 7.2V5.8a2.6 2.6 0 0 1 5.2 0v1.4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
    </svg>
  )
}

export default function AddToBag({ product, currency = 'AUD', quantity = 1, variant = 'button' }) {
  const { addItem } = useCart()
  const [added, setAdded] = useState(false)
  const unitPrice = payableAmount(product)
  if (unitPrice == null) return null

  function onClick(event) {
    event.preventDefault()
    event.stopPropagation()
    addItem({
      id: product.id,
      name: product.name,
      image: product.image,
      imageFit: product.imageFit,
      categoryLabel: product.categoryLabel || '',
      unitPrice,
      currency,
    }, quantity)
    setAdded(true)
    window.setTimeout(() => setAdded(false), 1400)
  }

  if (variant === 'icon') {
    return (
      <button
        type="button"
        className={`bag-add${added ? ' is-added' : ''}`}
        onClick={onClick}
        aria-label={added ? `${product.name} added to bag` : `Add ${product.name} to bag`}
        title={added ? 'Added' : 'Add to bag'}
      >
        <BagIcon />
      </button>
    )
  }

  return (
    <button type="button" className="mc-btn mc-btn-primary" onClick={onClick}>
      <BagIcon />
      {added ? 'Added to bag' : 'Add to bag'}
    </button>
  )
}
