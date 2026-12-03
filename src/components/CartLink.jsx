import { Link } from 'react-router-dom'
import { useCart } from '../cart/CartContext'

export default function CartLink({ className = '' }) {
  const { count } = useCart()

  return (
    <Link
      to="/cart"
      className={`cart-link ${className}`.trim()}
      aria-label={count ? `Bag, ${count} items` : 'Bag'}
    >
      <svg viewBox="0 0 20 20" width="18" height="18" fill="none" aria-hidden="true">
        <path d="M5.2 7.2h9.6l-.7 8.2H5.9L5.2 7.2Z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
        <path d="M7.4 7.2V5.8a2.6 2.6 0 0 1 5.2 0v1.4" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" />
      </svg>
      {count > 0 && <span className="cart-link__count">{count > 9 ? '9+' : count}</span>}
    </Link>
  )
}
