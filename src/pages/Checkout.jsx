import { Elements, PaymentElement, useElements, useStripe } from '@stripe/react-stripe-js'
import { loadStripe } from '@stripe/stripe-js'
import { useEffect, useMemo, useRef, useState } from 'react'
import { Link, Navigate, useNavigate } from 'react-router-dom'
import { createCheckout, fetchOrder, formatMoney, imageUrl } from '../api'
import { useCart } from '../cart/CartContext'
import { stripeAppearance } from '../checkout/stripeAppearance'
import MotiveActionButton, { MOTIVE_ACTION_STATES } from '../components/ui/MotiveActionButton'
import MotivePaymentButton, { friendlyPaymentError } from '../components/ui/MotivePaymentButton'
import { useTheme } from '../theme/ThemeProvider'

const SUCCESS_HOLD_MS = 640
const PENDING_HOLD_MS = 520

function wait(ms) {
  return new Promise((resolve) => {
    window.setTimeout(resolve, ms)
  })
}

const ORDER_KEY = 'mc_checkout_order'
const STRIPE_PK = import.meta.env.VITE_STRIPE_PUBLISHABLE_KEY || ''

const FULFILMENT_LABEL = {
  pickup: 'Workshop pickup',
  install: 'In-house install',
}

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

function OrderSummary({
  items,
  total,
  currency,
  fulfilment,
  mobileOpen,
  onToggleMobile,
  paySlot,
}) {
  return (
    <aside className={`checkout-summary${mobileOpen ? ' is-open' : ''}`}>
      <button
        type="button"
        className="checkout-summary__toggle"
        onClick={onToggleMobile}
        aria-expanded={mobileOpen}
      >
        <span>Order summary</span>
        <strong>{formatMoney(total, currency)}</strong>
      </button>

      <div className="checkout-summary__body">
        <div className="checkout-summary__head">
          <h2>Your order</h2>
          <Link to="/cart" className="checkout-summary__edit">Edit bag</Link>
        </div>

        <ul className="checkout-summary__items">
          {items.map((item) => (
            <li key={item.id}>
              <div className="checkout-summary__thumb">
                <img src={imageUrl(item.image)} alt="" />
              </div>
              <div className="checkout-summary__copy">
                <strong>{item.name}</strong>
                <span>Qty {item.quantity}</span>
              </div>
              <em>{formatMoney(item.unitPrice * item.quantity, item.currency || currency)}</em>
            </li>
          ))}
        </ul>

        <dl className="checkout-summary__totals">
          <div>
            <dt>Subtotal</dt>
            <dd>{formatMoney(total, currency)}</dd>
          </div>
          <div>
            <dt>Collection</dt>
            <dd>{FULFILMENT_LABEL[fulfilment] || 'Workshop pickup'}</dd>
          </div>
          <div className="is-total">
            <dt>Total</dt>
            <dd>{formatMoney(total, currency)}</dd>
          </div>
        </dl>

        {paySlot}

        <p className="checkout-summary__trust">
          Secure payments powered by Stripe. Amounts are calculated by Motive Customs.
        </p>
      </div>
    </aside>
  )
}

function StripeAppearanceSync({ theme }) {
  const elements = useElements()
  useEffect(() => {
    if (!elements) return
    elements.update({ appearance: stripeAppearance(theme) })
  }, [theme, elements])
  return null
}

function PaymentForm({ orderDraft, onPaid, theme, onPayStateChange }) {
  const stripe = useStripe()
  const elements = useElements()
  const [payState, setPayState] = useState(MOTIVE_ACTION_STATES.IDLE)
  const [error, setError] = useState('')
  const lockRef = useRef(false)

  useEffect(() => {
    onPayStateChange?.(payState, error)
  }, [payState, error, onPayStateChange])

  function setLifecycle(next, nextError = '') {
    setPayState(next)
    setError(nextError)
  }

  async function onPay(event) {
    event.preventDefault()
    if (!stripe || !elements) return
    if (lockRef.current) return
    if (
      payState === MOTIVE_ACTION_STATES.SUCCESS
      || payState === MOTIVE_ACTION_STATES.PENDING
      || payState === MOTIVE_ACTION_STATES.PROCESSING
      || payState === MOTIVE_ACTION_STATES.VALIDATING
    ) {
      return
    }

    lockRef.current = true
    setLifecycle(MOTIVE_ACTION_STATES.PROCESSING)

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
        const code = result.error.code || ''
        if (
          code === 'payment_intent_authentication_failure'
          || result.error.message?.toLowerCase().includes('authenticat')
        ) {
          setLifecycle(
            MOTIVE_ACTION_STATES.FAILED,
            friendlyPaymentError(result.error),
          )
          lockRef.current = false
          return
        }
        setLifecycle(MOTIVE_ACTION_STATES.FAILED, friendlyPaymentError(result.error))
        lockRef.current = false
        return
      }

      const status = result.paymentIntent?.status

      if (status === 'requires_action' || status === 'requires_confirmation') {
        setLifecycle(MOTIVE_ACTION_STATES.AUTHENTICATION_REQUIRED)
        lockRef.current = false
        return
      }

      if (status === 'succeeded') {
        setLifecycle(MOTIVE_ACTION_STATES.SUCCESS)
        await wait(SUCCESS_HOLD_MS)
        await onPaid('succeeded')
        return
      }

      if (status === 'processing') {
        setLifecycle(MOTIVE_ACTION_STATES.PENDING)
        await wait(PENDING_HOLD_MS)
        await onPaid('processing')
        return
      }

      if (status === 'requires_payment_method') {
        setLifecycle(
          MOTIVE_ACTION_STATES.FAILED,
          'Payment was not completed. Please check your details and try again.',
        )
        lockRef.current = false
        return
      }

      setLifecycle(
        MOTIVE_ACTION_STATES.FAILED,
        'We could not confirm this payment yet. Please try again or contact us.',
      )
      lockRef.current = false
    } catch (err) {
      setLifecycle(MOTIVE_ACTION_STATES.FAILED, friendlyPaymentError(err))
      lockRef.current = false
    }
  }

  return (
    <form className="checkout-pay" onSubmit={onPay} id="checkout-pay-form">
      <StripeAppearanceSync theme={theme} />
      <section className="checkout-panel">
        <div className="checkout-panel__head">
          <h2>Payment</h2>
          <span className="checkout-secure-pill">
            <svg viewBox="0 0 24 24" width="12" height="12" fill="none" stroke="currentColor" strokeWidth="1.8" aria-hidden="true">
              <rect x="5" y="11" width="14" height="10" rx="2" />
              <path d="M8 11V8a4 4 0 018 0v3" />
            </svg>
            Encrypted
          </span>
        </div>
        <div className="checkout-pay-frame">
          <PaymentElement
            options={{
              layout: {
                type: 'tabs',
                defaultCollapsed: false,
              },
            }}
          />
        </div>
        <p className="checkout-panel__note">
          Card details stay with Stripe and are never stored on this site.
        </p>
      </section>

      <MotivePaymentButton
        state={payState}
        amount={orderDraft.total}
        currency={orderDraft.currency}
        errorMessage={error}
        disabled={!stripe || !elements}
      />
    </form>
  )
}

export default function Checkout() {
  const { items, total, currency, clear } = useCart()
  const { theme } = useTheme()
  const navigate = useNavigate()
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [clientSecret, setClientSecret] = useState('')
  const [orderDraft, setOrderDraft] = useState(null)
  const [summaryOpen, setSummaryOpen] = useState(false)
  const [payUi, setPayUi] = useState({
    state: MOTIVE_ACTION_STATES.IDLE,
    error: '',
  })
  const paid = useRef(false)
  const onPayStateChange = useMemo(
    () => (state, error = '') => setPayUi({ state, error }),
    [],
  )

  const stripePromise = useMemo(
    () => (STRIPE_PK ? loadStripe(STRIPE_PK) : null),
    [],
  )

  const appearance = useMemo(() => stripeAppearance(theme), [theme])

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
    writeCheckoutOrder({
      ...draft,
      payment: {
        provider: 'stripe',
        status: paymentStatus,
      },
    })
    clear()
    navigate('/checkout/complete')
  }

  const summaryItems = orderDraft?.items || items
  const summaryTotal = orderDraft?.total ?? total
  const summaryCurrency = orderDraft?.currency || currency
  const fulfilment = orderDraft?.fulfilment || 'pickup'

  return (
    <div className="checkout-page checkout-page--premium">
      <div className="checkout-frame">
        <div className="checkout-layout">
          <div className="checkout-form">
            <header className="checkout-intro">
              <p className="checkout-intro__eyebrow">Checkout</p>
              <h1 className="checkout-intro__title">Checkout.</h1>
              <p className="checkout-intro__lead">
                The final step towards your next upgrade.
              </p>
            </header>

            {!clientSecret ? (
              <form className="checkout-details" onSubmit={onSubmitDetails}>
                <section className="checkout-panel">
                  <div className="checkout-panel__head">
                    <h2>Contact</h2>
                  </div>
                  <label className="lux-form-field">
                    <span>Full name *</span>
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
                </section>

                <section className="checkout-panel">
                  <div className="checkout-panel__head">
                    <h2>Vehicle & collection</h2>
                  </div>
                  <label className="lux-form-field">
                    <span>Vehicle</span>
                    <input
                      name="vehicle"
                      placeholder="e.g. Ford Ranger Raptor"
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
                </section>

                {error && <p className="checkout-error" role="alert">{error}</p>}

                <MotiveActionButton
                  type="submit"
                  state={busy ? MOTIVE_ACTION_STATES.PROCESSING : MOTIVE_ACTION_STATES.IDLE}
                  idleLabel="Continue to payment"
                  processingLabel="Preparing payment…"
                  disabled={busy}
                  showIcon={busy}
                  statusMessage={busy ? 'Please keep this page open.' : ''}
                />
              </form>
            ) : (
              <>
                <div className="checkout-order-meta">
                  <div>
                    <span>Order</span>
                    <strong>{orderDraft?.id}</strong>
                  </div>
                  <div>
                    <span>Customer</span>
                    <strong>{orderDraft?.contact?.name}</strong>
                    <em>{orderDraft?.contact?.email}</em>
                  </div>
                </div>

                {stripePromise && clientSecret ? (
                  <Elements
                    stripe={stripePromise}
                    options={{
                      clientSecret,
                      appearance,
                      fonts: [
                        {
                          cssSrc: 'https://fonts.googleapis.com/css2?family=Manrope:wght@400;500;600;700&display=swap',
                        },
                      ],
                    }}
                  >
                    <PaymentForm
                      orderDraft={orderDraft}
                      onPaid={onPaid}
                      theme={theme}
                      onPayStateChange={onPayStateChange}
                    />
                  </Elements>
                ) : (
                  <p className="checkout-error">Stripe could not load. Check the publishable key.</p>
                )}
                {error && <p className="checkout-error" role="alert">{error}</p>}
              </>
            )}
          </div>

          <OrderSummary
            items={summaryItems}
            total={summaryTotal}
            currency={summaryCurrency}
            fulfilment={fulfilment}
            mobileOpen={summaryOpen}
            onToggleMobile={() => setSummaryOpen((v) => !v)}
            paySlot={clientSecret ? (
              <MotivePaymentButton
                type="submit"
                form="checkout-pay-form"
                className="checkout-pay-btn--summary"
                state={payUi.state}
                amount={summaryTotal}
                currency={summaryCurrency}
                errorMessage={payUi.error}
                showStatus={false}
                disabled={
                  payUi.state === MOTIVE_ACTION_STATES.PROCESSING
                  || payUi.state === MOTIVE_ACTION_STATES.VALIDATING
                  || payUi.state === MOTIVE_ACTION_STATES.PENDING
                  || payUi.state === MOTIVE_ACTION_STATES.SUCCESS
                }
              />
            ) : null}
          />
        </div>
      </div>
    </div>
  )
}
