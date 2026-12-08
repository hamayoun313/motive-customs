import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { fetchOrder, formatMoney, imageUrl } from '../api'
import { readCheckoutOrder } from './Checkout'

const ORDER_KEY = 'mc_checkout_order'

const FULFILMENT = {
  pickup: 'Workshop pickup — 21 Ingrid Street, Dandenong',
  install: 'In-house install — we will confirm a time',
}

export default function CheckoutComplete() {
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
            <Link to="/shop" className="checkout-pay-btn checkout-pay-btn--inline">Back to the shop</Link>
          </div>
        </div>
      </div>
    )
  }

  const paid = order.payment?.status === 'paid'
  const processing = order.payment?.status === 'processing'

  return (
    <div className="checkout-page checkout-page--premium">
      <div className="checkout-frame checkout-frame--receipt">
        <header className="checkout-intro">
          <p className="checkout-intro__eyebrow">Order {order.id}</p>
          <h1 className="checkout-intro__title">
            {paid ? 'Payment received.' : processing ? 'Payment processing.' : 'Checkout saved.'}
          </h1>
          <p className="checkout-intro__lead">
            {paid
              ? `${order.contact.name}, thank you. We will be in touch about collection.`
              : processing
                ? `${order.contact.name}, Stripe is still confirming this payment.`
                : `${order.contact.name}, your parts are held in this checkout. Payment has not been taken.`}
          </p>
        </header>

        <article className="checkout-receipt">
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
          <Link to="/shop" className="checkout-pay-btn">Back to the shop</Link>
        </article>
      </div>
    </div>
  )
}
