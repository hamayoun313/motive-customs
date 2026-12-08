import { useEffect, useState } from 'react'
import { Link, useSearchParams } from 'react-router-dom'
import { fetchOrder, formatMoney, imageUrl } from '../api'
import { readCheckoutOrder } from './Checkout'

const ORDER_KEY = 'mc_checkout_order'

const FULFILMENT = {
  pickup: 'Workshop pickup — 21 Ingrid Street, Dandenong',
  install: 'In-house install — we will confirm a time',
}

function normalizeOrder(raw) {
  if (!raw) return null
  if (raw.contact) return raw
  return {
    id: raw.id,
    contact: raw.contact || {
      name: raw.contact?.name,
      email: raw.contact?.email,
      phone: raw.contact?.phone,
    },
    vehicle: raw.vehicle,
    fulfilment: raw.fulfilment,
    notes: raw.notes,
    currency: raw.currency,
    total: Number(raw.total),
    items: (raw.items || []).map((item) => ({
      id: item.id,
      name: item.name,
      image: item.image,
      quantity: item.quantity,
      unitPrice: Number(item.unitPrice),
    })),
    payment: {
      provider: 'stripe',
      status: raw.status === 'paid' ? 'paid' : raw.status,
    },
  }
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
          if (!cancelled) setOrder(normalizeOrder(local))
        }
      } else if (!cancelled) {
        setOrder(normalizeOrder(local))
      }
      if (!cancelled) setLoading(false)
    }
    load()
    return () => { cancelled = true }
  }, [params])

  if (loading) {
    return (
      <div className="checkout-page">
        <section className="checkout-main">
          <div className="page-wrap">
            <div className="checkout-empty">
              <p>Confirming your payment…</p>
            </div>
          </div>
        </section>
      </div>
    )
  }

  if (!order) {
    return (
      <div className="checkout-page">
        <section className="checkout-main">
          <div className="page-wrap">
            <div className="checkout-empty">
              <p>There is no order waiting on this device.</p>
              <Link to="/shop" className="mc-btn mc-btn-primary">Back to the shop</Link>
            </div>
          </div>
        </section>
      </div>
    )
  }

  const paid = order.payment?.status === 'paid'
  const processing = order.payment?.status === 'processing'

  return (
    <div className="checkout-page">
      <section className="checkout-intro">
        <div className="page-wrap">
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
        </div>
      </section>

      <section className="checkout-main">
        <div className="page-wrap checkout-receipt-wrap">
          <article className="checkout-receipt">
            <div className="checkout-receipt__status">
              {paid ? 'Paid' : processing ? 'Processing' : 'Awaiting Stripe'}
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
                  <img src={imageUrl(item.image)} alt="" />
                  <div>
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
            <Link to="/shop" className="mc-btn mc-btn-primary">Back to the shop</Link>
          </article>
        </div>
      </section>
    </div>
  )
}
