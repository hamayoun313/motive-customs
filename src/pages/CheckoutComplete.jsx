import { Link } from 'react-router-dom'
import { formatMoney, imageUrl } from '../api'
import { readCheckoutOrder } from './Checkout'

const FULFILMENT = {
  pickup: 'Workshop pickup — 21 Ingrid Street, Dandenong',
  install: 'In-house install — we will confirm a time',
}

export default function CheckoutComplete() {
  const order = readCheckoutOrder()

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

  return (
    <div className="checkout-page">
      <section className="checkout-intro">
        <div className="page-wrap">
          <p className="checkout-intro__eyebrow">Order {order.id}</p>
          <h1 className="checkout-intro__title">Ready for Stripe.</h1>
          <p className="checkout-intro__lead">
            {order.contact.name}, your parts are held in this checkout. Payment has not been taken.
          </p>
        </div>
      </section>

      <section className="checkout-main">
        <div className="page-wrap checkout-receipt-wrap">
          <article className="checkout-receipt">
            <div className="checkout-receipt__status">Awaiting Stripe</div>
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
