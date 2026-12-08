import { useEffect, useMemo, useState } from 'react'
import { Link, useParams } from 'react-router-dom'
import { formatMoney, imageUrl } from '../../api'
import AdminPageShell from '../components/AdminPageShell'
import { adminApi } from '../api'

const REASONS = [
  ['requested_by_customer', 'Requested by customer'],
  ['duplicate', 'Duplicate'],
  ['fraudulent', 'Fraudulent'],
  ['other', 'Other'],
]

const FULFILMENT = {
  pickup: 'Workshop pickup — 21 Ingrid Street, Dandenong',
  install: 'In-house install',
}

function statusClass(status) {
  if (status === 'paid') return 'is-success'
  if (status === 'partially_refunded') return 'is-warning'
  if (status === 'refunded') return 'is-muted'
  if (status === 'failed') return 'is-danger'
  return 'is-warning'
}

export default function AdminOrderDetail() {
  const { id } = useParams()
  const [order, setOrder] = useState(null)
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)
  const [amount, setAmount] = useState('')
  const [reason, setReason] = useState('requested_by_customer')
  const [note, setNote] = useState('')

  async function load() {
    setError('')
    try {
      const data = await adminApi.order(id)
      setOrder(data)
      setAmount(String(data.amountRemaining ?? ''))
    } catch (e) {
      setError(e.message)
    }
  }

  useEffect(() => { load() }, [id])

  const canRefund = useMemo(() => {
    if (!order) return false
    return (
      ['paid', 'partially_refunded'].includes(order.status)
      && Number(order.amountRemaining) > 0
    )
  }, [order])

  async function onRefund(event) {
    event.preventDefault()
    if (!order || busy) return
    const refundAmount = amount === '' ? Number(order.amountRemaining) : Number(amount)
    if (!Number.isFinite(refundAmount) || refundAmount <= 0) {
      setError('Enter a valid refund amount.')
      return
    }
    if (refundAmount > Number(order.amountRemaining) + 0.0001) {
      setError('Refund exceeds the remaining balance.')
      return
    }
    if (reason === 'other' && !note.trim()) {
      setError('A note is required for “Other”.')
      return
    }
    const label = formatMoney(refundAmount, order.currency)
    if (!confirm(`Refund ${label} from order ${order.id}? This cannot be undone.`)) return

    setBusy(true)
    setError('')
    try {
      const payload = { reason, note: note.trim() }
      if (amount !== '') payload.amount = refundAmount
      const updated = await adminApi.refundOrder(order.id, payload)
      setOrder(updated)
      setAmount(String(updated.amountRemaining ?? '0'))
      setNote('')
    } catch (e) {
      setError(e.message)
    } finally {
      setBusy(false)
    }
  }

  if (!order && !error) {
    return (
      <AdminPageShell eyebrow="Orders" title="Order" lead="Loading…">
        <div className="admin-panel admin-state"><p>Loading…</p></div>
      </AdminPageShell>
    )
  }

  if (!order) {
    return (
      <AdminPageShell eyebrow="Orders" title="Order" lead="Could not load this order.">
        <div className="admin-panel admin-state admin-state--error"><p>{error}</p></div>
        <Link to="/admin/orders" className="mc-btn mc-btn-ghost">Back to orders</Link>
      </AdminPageShell>
    )
  }

  return (
    <AdminPageShell
      eyebrow="Orders"
      title={order.id}
      lead={`${order.customerName} · ${order.customerEmail}`}
      actions={<Link to="/admin/orders" className="mc-btn mc-btn-ghost">All orders</Link>}
    >
      {error && <p className="admin-inline-error">{error}</p>}

      <div className="admin-order-grid">
        <section className="admin-panel admin-order-panel">
          <div className="admin-order-panel__head">
            <h2>Summary</h2>
            <span className={`admin-status ${statusClass(order.status)}`}>
              {String(order.status).replace(/_/g, ' ')}
            </span>
          </div>
          <dl className="admin-order-meta">
            <div>
              <dt>Total</dt>
              <dd>{formatMoney(order.amountTotal, order.currency)}</dd>
            </div>
            <div>
              <dt>Refunded</dt>
              <dd>{formatMoney(order.amountRefunded || 0, order.currency)}</dd>
            </div>
            <div>
              <dt>Remaining</dt>
              <dd>{formatMoney(order.amountRemaining || 0, order.currency)}</dd>
            </div>
            <div>
              <dt>Paid at</dt>
              <dd>{order.paidAt ? new Date(order.paidAt).toLocaleString('en-AU') : '—'}</dd>
            </div>
            <div>
              <dt>Collection</dt>
              <dd>{FULFILMENT[order.fulfilment] || order.fulfilment || '—'}</dd>
            </div>
            <div>
              <dt>Vehicle</dt>
              <dd>{order.vehicle || '—'}</dd>
            </div>
            <div>
              <dt>Phone</dt>
              <dd>{order.customerPhone || '—'}</dd>
            </div>
            <div>
              <dt>Stripe PaymentIntent</dt>
              <dd className="admin-order-mono">{order.stripePaymentIntentId || '—'}</dd>
            </div>
          </dl>
          {order.notes && (
            <p className="admin-order-notes"><strong>Notes:</strong> {order.notes}</p>
          )}
        </section>

        <section className="admin-panel admin-order-panel">
          <div className="admin-order-panel__head">
            <h2>Items</h2>
          </div>
          <ul className="admin-order-items">
            {(order.items || []).map((item) => (
              <li key={`${item.id}-${item.product_name}`}>
                <img src={imageUrl(item.image)} alt="" />
                <div>
                  <strong>{item.product_name || item.name}</strong>
                  <span>Qty {item.quantity} · {formatMoney(item.unitPrice, order.currency)} each</span>
                </div>
                <em>{formatMoney(item.lineTotal ?? (Number(item.unitPrice) * item.quantity), order.currency)}</em>
              </li>
            ))}
          </ul>
        </section>

        {canRefund && (
          <section className="admin-panel admin-order-panel">
            <div className="admin-order-panel__head">
              <h2>Refund</h2>
            </div>
            <form className="admin-order-refund" onSubmit={onRefund}>
              <label className="lux-form-field">
                <span>Amount ({order.currency})</span>
                <input
                  type="number"
                  min="0.01"
                  step="0.01"
                  max={order.amountRemaining}
                  value={amount}
                  onChange={(e) => setAmount(e.target.value)}
                  className="lux-form-input"
                  required
                />
              </label>
              <label className="lux-form-field">
                <span>Reason</span>
                <select
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                  className="lux-form-input"
                >
                  {REASONS.map(([value, label]) => (
                    <option key={value} value={value}>{label}</option>
                  ))}
                </select>
              </label>
              <label className="lux-form-field">
                <span>Note {reason === 'other' ? '*' : '(optional)'}</span>
                <textarea
                  rows={3}
                  value={note}
                  onChange={(e) => setNote(e.target.value)}
                  className="lux-form-input lux-form-input--area"
                />
              </label>
              <button type="submit" className="mc-btn mc-btn-primary" disabled={busy}>
                {busy ? 'Refunding…' : `Refund ${formatMoney(amount || order.amountRemaining, order.currency)}`}
              </button>
            </form>
          </section>
        )}

        <section className="admin-panel admin-order-panel">
          <div className="admin-order-panel__head">
            <h2>Refund history</h2>
          </div>
          {(order.refunds || []).length === 0 ? (
            <p className="admin-order-empty">No refunds yet.</p>
          ) : (
            <ul className="admin-order-refunds">
              {order.refunds.map((refund) => (
                <li key={refund.id}>
                  <div>
                    <strong>{formatMoney(refund.amount, order.currency)}</strong>
                    <span>{String(refund.reason).replace(/_/g, ' ')}</span>
                    {refund.note ? <em>{refund.note}</em> : null}
                  </div>
                  <div>
                    <span>{refund.createdBy || 'admin'}</span>
                    <span>{refund.createdAt ? new Date(refund.createdAt).toLocaleString('en-AU') : ''}</span>
                    <span className="admin-order-mono">{refund.stripeRefundId || '—'}</span>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>
      </div>
    </AdminPageShell>
  )
}
