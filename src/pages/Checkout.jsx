import { useRef, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { formatMoney, imageUrl } from '../api'
import { useCart } from '../cart/CartContext'

const ORDER_KEY = 'mc_checkout_order'

export function readCheckoutOrder() {
  try {
    const raw = sessionStorage.getItem(ORDER_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

export default function Checkout() {
  const { items, total, currency, clear } = useCart()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const submitted = useRef(false)

  if (!items.length && !submitted.current) return <Navigate to="/cart" replace />

  function onSubmit(event) {
    event.preventDefault()
    setError('')
    const form = new FormData(event.currentTarget)
    const name = String(form.get('name') || '').trim()
    const email = String(form.get('email') || '').trim()
    const phone = String(form.get('phone') || '').trim()
    if (!name || !email) {
      setError('Name and email are required.')
      return
    }
    submitted.current = true

    const order = {
      id: `MC-${Date.now().toString(36).toUpperCase()}`,
      createdAt: new Date().toISOString(),
      contact: { name, email, phone },
      vehicle: String(form.get('vehicle') || '').trim(),
      fulfilment: form.get('fulfilment') || 'pickup',
      notes: String(form.get('notes') || '').trim(),
      currency,
      total,
      items: items.map((item) => ({
        id: item.id,
        name: item.name,
        image: item.image,
        quantity: item.quantity,
        unitPrice: item.unitPrice,
      })),
      payment: {
        provider: 'stripe',
        status: 'awaiting',
      },
    }

    try {
      sessionStorage.setItem(ORDER_KEY, JSON.stringify(order))
    } catch {
      setError('Could not save this order in the browser.')
      return
    }
    clear()
    navigate('/checkout/complete')
  }

  return (
    <div className="checkout-page">
      <section className="checkout-intro">
        <div className="page-wrap">
          <p className="checkout-intro__eyebrow">Checkout</p>
          <h1 className="checkout-intro__title">Secure payment with Stripe.</h1>
          <p className="checkout-intro__lead">
            Tell us who the order is for. Card details stay with Stripe and are never stored on this site.
          </p>
        </div>
      </section>

      <section className="checkout-main">
        <div className="page-wrap">
          <form className="checkout-layout" onSubmit={onSubmit}>
            <div className="checkout-form">
              <fieldset className="checkout-block">
                <legend>Contact</legend>
                <label className="lux-form-field">
                  <span>Name *</span>
                  <input name="name" required autoComplete="name" className="lux-form-input" />
                </label>
                <div className="checkout-form__row">
                  <label className="lux-form-field">
                    <span>Email *</span>
                    <input name="email" type="email" required autoComplete="email" className="lux-form-input" />
                  </label>
                  <label className="lux-form-field">
                    <span>Phone</span>
                    <input name="phone" type="tel" autoComplete="tel" className="lux-form-input" />
                  </label>
                </div>
              </fieldset>

              <fieldset className="checkout-block">
                <legend>Vehicle & collection</legend>
                <label className="lux-form-field">
                  <span>Vehicle</span>
                  <input
                    name="vehicle"
                    placeholder="e.g. 2021 Ford Ranger Raptor"
                    className="lux-form-input"
                  />
                </label>
                <div className="checkout-choice">
                  <label>
                    <input type="radio" name="fulfilment" value="pickup" defaultChecked />
                    <span>
                      <strong>Workshop pickup</strong>
                      <em>Collect from 21 Ingrid Street, Dandenong.</em>
                    </span>
                  </label>
                  <label>
                    <input type="radio" name="fulfilment" value="install" />
                    <span>
                      <strong>Book install</strong>
                      <em>We fit the parts in-house and confirm a time.</em>
                    </span>
                  </label>
                </div>
                <label className="lux-form-field">
                  <span>Notes</span>
                  <textarea name="notes" rows={3} className="lux-form-input lux-form-input--area" />
                </label>
              </fieldset>

              <fieldset className="checkout-block pay-panel">
                <legend>Payment</legend>
                <div className="pay-panel__head">
                  <p>Card, wallet, or bank methods appear here through Stripe.</p>
                  <span>Secured by Stripe</span>
                </div>
                <div className="pay-frame" aria-hidden="true">
                  <div className="pay-frame__field">
                    <span>Card number</span>
                    <span>•••• •••• •••• ••••</span>
                  </div>
                  <div className="pay-frame__split">
                    <div className="pay-frame__field">
                      <span>Expiry</span>
                      <span>MM / YY</span>
                    </div>
                    <div className="pay-frame__field">
                      <span>CVC</span>
                      <span>•••</span>
                    </div>
                  </div>
                </div>
                <p className="pay-panel__note">
                  This screen is the checkout shell. Stripe will mount the live card field in this frame once the payment API is connected. No card is charged from this page.
                </p>
              </fieldset>

              {error && <p className="quote-error">{error}</p>}

              <button type="submit" className="mc-btn mc-btn-primary checkout-submit">
                Save order for Stripe
              </button>
            </div>

            <aside className="checkout-summary">
              <h2>Order</h2>
              <ul className="checkout-summary__items">
                {items.map((item) => (
                  <li key={item.id}>
                    <img src={imageUrl(item.image)} alt="" />
                    <div>
                      <strong>{item.name}</strong>
                      <span>Qty {item.quantity}</span>
                    </div>
                    <em>{formatMoney(item.unitPrice * item.quantity, item.currency)}</em>
                  </li>
                ))}
              </ul>
              <dl>
                <div className="is-total">
                  <dt>Total</dt>
                  <dd>{formatMoney(total, currency)}</dd>
                </div>
              </dl>
              <Link to="/cart" className="checkout-summary__back">Edit bag</Link>
            </aside>
          </form>
        </div>
      </section>
    </div>
  )
}
