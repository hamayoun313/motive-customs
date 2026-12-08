import { useEffect, useState } from 'react'
import { Link, useNavigate, useSearchParams } from 'react-router-dom'
import { fetchOrder, formatMoney, imageUrl } from '../api'
import MotiveActionButton, { MOTIVE_ACTION_STATES } from '../components/ui/MotiveActionButton'
import PaymentSuccessMark from '../components/ui/PaymentSuccessMark'
import { readCheckoutOrder } from './Checkout'

const ORDER_KEY = 'mc_checkout_order'

const FULFILMENT = {
  pickup: 'Workshop pickup — 21 Ingrid Street, Dandenong',
  install: 'In-house install — we will confirm a time',
}

export default function CheckoutComplete() {
  const navigate = useNavigate()
  const [params] = useSearchParams()
  const [order, setOrder] = useState(() => readCheckoutOrder())
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    let cancelled = false
    async function load() {
      const local = readCheckoutOrder()
      const intent = params.get('payment_intent')
      const orderId = local?.id
      if (orderId) {
        try {
          const remote = await fetchOrder(orderId)
          if (!cancelled) {
            const next = {
              id: remote.id,
              contact: remote.contact,
              vehicle: remote.vehicle,
              fulfilment: remote.fulfilment,
              notes: remote.notes,
              currency: remote.currency,
              total: Number(remote.total),
              items: (remote.items || []).map((item) => ({
                id: item.id,
                name: item.name,
                image: item.image,
                quantity: item.quantity,
                unitPrice: Number(item.unitPrice),
              })),
              payment: {
                provider: 'stripe',
                status: remote.status === 'paid'
                  ? 'paid'
                  : intent
                    ? 'processing'
                    : remote.status,
              },
            }
            setOrder(next)
            try {
              sessionStorage.setItem(ORDER_KEY, JSON.stringify(next))
            } catch {
              /* ignore */
            }
          }
        } catch {
          if (!cancelled) setOrder(local)
        }
      } else if (!cancelled) {
        setOrder(local)
      }
      if (!cancelled) setLoading(false)
    }
    load()
    return () => { cancelled = true }
  }, [params])

  if (loading) {
    return (
      <div className="checkout-page checkout-page--premium">
        <div className="checkout-frame">
          <div className="checkout-empty checkout-empty--center">
            <span className="checkout-spinner" aria-hidden="true" />
            <p>Confirming your payment…</p>
          </div>
        </div>
      </div>
    )
  }

  if (!order) {
    return (
      <div className="checkout-page checkout-page--premium">
        <div className="checkout-frame">
          <div className="checkout-empty checkout-empty--center">
            <p>There is no order waiting on this device.</p>
            <Link to="/shop" className="mc-action-btn mc-action-btn--link">
              Continue shopping
            </Link>
          </div>
        </div>
      </div>
    )
  }

  const paid = order.payment?.status === 'paid'
  const processing = order.payment?.status === 'processing'
  const customerName = order.contact?.name || 'there'

  return (
    <div className="checkout-page checkout-page--premium">
      <div className="checkout-frame checkout-frame--receipt">
        <header className="checkout-confirm-hero">
          {paid ? (
            <PaymentSuccessMark label="Payment successful" />
          ) : null}
          <h1 className="checkout-confirm-hero__title">
            {paid
              ? 'Payment successful'
              : processing
                ? 'Payment processing'
                : 'Checkout saved'}
          </h1>
          <p className="checkout-confirm-hero__lead">
            {paid
              ? `Thank you for choosing Motive Customs, ${customerName}.`
              : processing
                ? `${customerName}, Stripe is still confirming this payment. Please keep this page for your records.`
                : `${customerName}, your parts are held in this checkout. Payment has not been taken.`}
          </p>
          <div className="checkout-confirm-hero__meta">
            <span>
              Order <strong>{order.id}</strong>
            </span>
            <span>
              Total <strong>{formatMoney(order.total, order.currency)}</strong>
            </span>
          </div>
        </header>

        {processing ? (
          <p className="checkout-pending-note" role="status">
            This payment is still pending confirmation. You will receive an email once Stripe finalises the charge. Do not pay again unless we ask you to.
          </p>
        ) : null}

        <article className="checkout-receipt is-confirm-enter">
          <div className={`checkout-receipt__status${paid ? ' is-paid' : ''}${processing ? ' is-processing' : ''}`}>
            {paid ? 'Paid' : processing ? 'Processing' : 'Awaiting payment'}
          </div>
          <dl className="checkout-receipt__meta">
            <div>
              <dt>Email</dt>
              <dd>{order.contact.email}</dd>
            </div>
            {order.contact.phone && (
              <div>
                <dt>Phone</dt>
                <dd>{order.contact.phone}</dd>
              </div>
            )}
            {order.vehicle && (
              <div>
                <dt>Vehicle</dt>
                <dd>{order.vehicle}</dd>
              </div>
            )}
            <div>
              <dt>Collection</dt>
              <dd>{FULFILMENT[order.fulfilment] || FULFILMENT.pickup}</dd>
            </div>
          </dl>
          <ul className="checkout-summary__items">
            {order.items.map((item) => (
              <li key={item.id}>
                <div className="checkout-summary__thumb">
                  <img src={imageUrl(item.image)} alt="" />
                </div>
                <div className="checkout-summary__copy">
                  <strong>{item.name}</strong>
                  <span>Qty {item.quantity}</span>
                </div>
                <em>{formatMoney(item.unitPrice * item.quantity, order.currency)}</em>
              </li>
            ))}
          </ul>
          <p className="checkout-receipt__total">
            <span>Total</span>
            <strong>{formatMoney(order.total, order.currency)}</strong>
          </p>
          {order.notes && <p className="checkout-receipt__notes">{order.notes}</p>}
          <MotiveActionButton
            type="button"
            state={MOTIVE_ACTION_STATES.IDLE}
            idleLabel="Continue shopping"
            showStatus={false}
            showIcon={false}
            onClick={() => navigate('/shop')}
          />
        </article>
      </div>
    </div>
  )
}
