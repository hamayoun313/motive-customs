import { Link } from 'react-router-dom'
import { formatMoney, imageUrl } from '../api'
import { useCart } from '../cart/CartContext'

export default function Cart() {
  const { items, total, currency, setQuantity, removeItem } = useCart()

  return (
    <div className="checkout-page">
      <section className="checkout-intro">
        <div className="page-wrap">
          <p className="checkout-intro__eyebrow">Bag</p>
          <h1 className="checkout-intro__title">Your selected parts.</h1>
          <p className="checkout-intro__lead">
            Review the pieces, then continue to checkout. Card payment is taken with Stripe.
          </p>
        </div>
      </section>

      <section className="checkout-main">
        <div className="page-wrap">
          {items.length === 0 ? (
            <div className="checkout-empty">
              <p>Your bag is empty.</p>
              <Link to="/shop" className="mc-btn mc-btn-primary">Browse the shop</Link>
            </div>
          ) : (
            <div className="checkout-layout">
              <ul className="bag-list">
                {items.map((item) => (
                  <li key={item.id} className="bag-item">
                    <Link to={`/shop/${item.id}`} className="bag-item__media">
                      <img
                        src={imageUrl(item.image)}
                        alt=""
                        className={item.imageFit === 'contain' ? 'is-contain' : ''}
                      />
                    </Link>
                    <div className="bag-item__copy">
                      <p className="bag-item__cat">{item.categoryLabel}</p>
                      <h2 className="bag-item__name">
                        <Link to={`/shop/${item.id}`}>{item.name}</Link>
                      </h2>
                      <p className="bag-item__unit">{formatMoney(item.unitPrice, item.currency)} each</p>
                    </div>
                    <div className="bag-item__qty">
                      <button
                        type="button"
                        aria-label={`Decrease ${item.name}`}
                        onClick={() => setQuantity(item.id, item.quantity - 1)}
                        disabled={item.quantity <= 1}
                      >
                        −
                      </button>
                      <span>{item.quantity}</span>
                      <button
                        type="button"
                        aria-label={`Increase ${item.name}`}
                        onClick={() => setQuantity(item.id, item.quantity + 1)}
                        disabled={item.quantity >= 9}
                      >
                        +
                      </button>
                    </div>
                    <div className="bag-item__total">
                      {formatMoney(item.unitPrice * item.quantity, item.currency)}
                    </div>
                    <button
                      type="button"
                      className="bag-item__remove"
                      onClick={() => removeItem(item.id)}
                    >
                      Remove
                    </button>
                  </li>
                ))}
              </ul>

              <aside className="checkout-summary">
                <h2>Summary</h2>
                <dl>
                  <div>
                    <dt>Subtotal</dt>
                    <dd>{formatMoney(total, currency)}</dd>
                  </div>
                  <div>
                    <dt>Payment</dt>
                    <dd>Stripe</dd>
                  </div>
                  <div className="is-total">
                    <dt>Total</dt>
                    <dd>{formatMoney(total, currency)}</dd>
                  </div>
                </dl>
                <p>Prices are in {currency}. Workshop install can be arranged at checkout.</p>
                <Link to="/checkout" className="mc-btn mc-btn-primary checkout-summary__cta">
                  Checkout
                </Link>
                <Link to="/shop" className="checkout-summary__back">Continue shopping</Link>
              </aside>
            </div>
          )}
        </div>
      </section>
    </div>
  )
}
