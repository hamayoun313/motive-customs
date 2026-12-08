import { Elements, PaymentElement, useElements, useStripe } from '@stripe/react-stripe-js'
import { loadStripe } from '@stripe/stripe-js'
import { useMemo, useRef, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { createCheckout, formatMoney, imageUrl } from '../api'
import { useCart } from '../cart/CartContext'

const ORDER_KEY = 'mc_checkout_order'
const STRIPE_PK = import.meta.env.VITE_STRIPE_PUBLISHABLE_KEY || ''

export function readCheckoutOrder() {
  try {
    const raw = sessionStorage.getItem(ORDER_KEY)
    return raw ? JSON.parse(raw) : null
  } catch {
    return null
  }
}

function writeCheckoutOrder(order) {
  sessionStorage.setItem(ORDER_KEY, JSON.stringify(order))
}

function PaymentForm({ orderDraft, onPaid }) {
  const stripe = useStripe()
  const elements = useElements()
  const [busy, setBusy] = useState(false)
  const [error, setError] = useState('')

  async function onPay(event) {
    event.preventDefault()
    if (!stripe || !elements) return
    setBusy(true)
    setError('')
    try {
      const result = await stripe.confirmPayment({
        elements,
        redirect: 'if_required',
        confirmParams: {
          return_url: `${window.location.origin}/checkout/complete`,
          receipt_email: orderDraft.contact.email,
        },
      })
      if (result.error) {
        setError(result.error.message || 'Payment failed.')
        return
      }
      const status = result.paymentIntent?.status
      if (status === 'succeeded' || status === 'processing') {
        onPaid(status)
        return
      }
      setError(`Payment status: ${status || 'unknown'}`)
    } catch (err) {
      setError(err.message || 'Payment failed.')
    } finally {
      setBusy(false)
    }
  }

  return (
    <form className="checkout-pay" onSubmit={onPay}>
      <fieldset className="checkout-block pay-panel">
        <legend>Payment</legend>
        <span className="pay-panel__badge">Secured by Stripe</span>
        <div className="pay-frame pay-frame--live">
          <PaymentElement
            options={{
              layout: 'tabs',
            }}
          />
        </div>
        <p className="pay-panel__note">
          Card details stay with Stripe. Amount is calculated by Motive Customs.
        </p>
      </fieldset>
      {error && <p className="quote-error">{error}</p>}
      <button
        type="submit"
        disabled={!stripe || busy}
        className="mc-btn mc-btn-primary checkout-submit"
      >
        {busy ? 'Processing…' : `Pay ${formatMoney(orderDraft.total, orderDraft.currency)}`}
      </button>
    </form>
  )
}

export default function Checkout() {
  const { items, total, currency, clear } = useCart()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [clientSecret, setClientSecret] = useState('')
  const [orderDraft, setOrderDraft] = useState(null)
  const paid = useRef(false)

  const stripePromise = useMemo(
    () => (STRIPE_PK ? loadStripe(STRIPE_PK) : null),
    [],
  )

  if (!items.length && !orderDraft && !paid.current) {
    return <Navigate to="/cart" replace />
  }

  async function onSubmitDetails(event) {
    event.preventDefault()
    setError('')
    if (!STRIPE_PK) {
      setError('Stripe publishable key is missing. Add VITE_STRIPE_PUBLISHABLE_KEY and redeploy.')
      return
    }
    const form = new FormData(event.currentTarget)
    const name = String(form.get('name') || '').trim()
    const email = String(form.get('email') || '').trim()
    const phone = String(form.get('phone') || '').trim()
    if (!name || !email) {
      setError('Name and email are required.')
      return
    }

    setBusy(true)
    try {
      const payload = {
        name,
        email,
        phone,
        vehicle: String(form.get('vehicle') || '').trim(),
        fulfilment: form.get('fulfilment') || 'pickup',
        notes: String(form.get('notes') || '').trim(),
        items: items.map((item) => ({
          id: item.id,
          quantity: item.quantity,
        })),
      }
      const data = await createCheckout(payload)
      const draft = {
        id: data.orderId,
        createdAt: new Date().toISOString(),
        contact: { name, email, phone },
        vehicle: payload.vehicle,
        fulfilment: payload.fulfilment,
        notes: payload.notes,
        currency: data.currency || currency,
        total: Number(data.amount ?? total),
        items: items.map((item) => ({
          id: item.id,
          name: item.name,
          image: item.image,
          quantity: item.quantity,
          unitPrice: item.unitPrice,
        })),
        payment: {
          provider: 'stripe',
          status: 'requires_payment',
        },
      }
      writeCheckoutOrder(draft)
      setOrderDraft(draft)
      setClientSecret(data.clientSecret)
    } catch (err) {
      setError(err.message || 'Could not start checkout.')
    } finally {
      setBusy(false)
    }
  }

  async function onPaid(status) {
    paid.current = true
    const draft = orderDraft || readCheckoutOrder()
    let paymentStatus = status === 'succeeded' ? 'paid' : 'processing'
    if (draft?.id) {
      try {
        const remote = await fetchOrder(draft.id)
        if (remote.status === 'paid') paymentStatus = 'paid'
      } catch {
        /* receipt page will refresh status */
      }
    }
    const next = {
      ...draft,
      payment: {
        provider: 'stripe',
        status: paymentStatus,
      },
    }
    writeCheckoutOrder(next)
    clear()
    navigate('/checkout/complete')
  }

  const summaryItems = orderDraft?.items || items
  const summaryTotal = orderDraft?.total ?? total
  const summaryCurrency = orderDraft?.currency || currency

  return (
    <div className="checkout-page">
      <section className="checkout-main">
        <div className="page-wrap">
          <div className="checkout-layout">
            <div className="checkout-form">
              <header className="checkout-intro">
                <p className="checkout-intro__eyebrow">Checkout</p>
                <h1 className="checkout-intro__title">
                  {clientSecret ? 'Secure payment with Stripe.' : 'Who is this order for?'}
                </h1>
                <p className="checkout-intro__lead">
                  {clientSecret
                    ? 'Card details stay with Stripe and are never stored on this site.'
                    : 'Tell us who the order is for. Card details stay with Stripe and are never stored on this site.'}
                </p>
              </header>

              {!clientSecret ? (
                <form onSubmit={onSubmitDetails}>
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
                      <textarea name="notes" rows={2} className="lux-form-input lux-form-input--area" />
                    </label>
                  </fieldset>

                  {error && <p className="quote-error">{error}</p>}

                  <button type="submit" disabled={busy} className="mc-btn mc-btn-primary checkout-submit">
                    {busy ? 'Preparing payment…' : 'Continue to payment'}
                  </button>
                </form>
              ) : (
                <>
                  <div className="checkout-order-chip">
                    <strong>Order {orderDraft?.id}</strong>
                    <span>
                      Paying as {orderDraft?.contact?.name} · {orderDraft?.contact?.email}
                    </span>
                  </div>
                  {stripePromise && clientSecret ? (
                    <Elements
                      stripe={stripePromise}
                      options={{
                        clientSecret,
                        appearance: {
                          theme: 'night',
                          variables: {
                            colorPrimary: '#f5f5f5',
                            colorBackground: '#141414',
                            colorText: '#f5f5f5',
                            borderRadius: '10px',
                            spacingUnit: '3px',
                            fontSizeBase: '14px',
                          },
                          rules: {
                            '.Tab': {
                              padding: '8px 10px',
                            },
                            '.Input': {
                              padding: '10px 12px',
                            },
                          },
                        },
                      }}
                    >
                      <PaymentForm orderDraft={orderDraft} onPaid={onPaid} />
                    </Elements>
                  ) : (
                    <p className="quote-error">Stripe could not load. Check the publishable key.</p>
                  )}
                  {error && <p className="quote-error">{error}</p>}
                </>
              )}
            </div>

            <aside className="checkout-summary">
              <h2>Order</h2>
              <ul className="checkout-summary__items">
                {summaryItems.map((item) => (
                  <li key={item.id}>
                    <img src={imageUrl(item.image)} alt="" />
                    <div>
                      <strong>{item.name}</strong>
                      <span>Qty {item.quantity}</span>
                    </div>
                    <em>{formatMoney(item.unitPrice * item.quantity, item.currency || summaryCurrency)}</em>
                  </li>
                ))}
              </ul>
              <dl>
                <div className="is-total">
                  <dt>Total</dt>
                  <dd>{formatMoney(summaryTotal, summaryCurrency)}</dd>
                </div>
              </dl>
              <Link to="/cart" className="checkout-summary__back">Edit bag</Link>
            </aside>
          </div>
        </div>
      </section>
    </div>
  )
}
