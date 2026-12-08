import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { formatMoney } from '../../api'
import AdminPageShell from '../components/AdminPageShell'
import { adminApi } from '../api'

const FILTERS = [
  ['', 'All'],
  ['paid', 'Paid'],
  ['partially_refunded', 'Partially refunded'],
  ['refunded', 'Refunded'],
  ['requires_payment', 'Awaiting payment'],
  ['failed', 'Failed'],
]

function statusClass(status) {
  if (status === 'paid') return 'is-success'
  if (status === 'partially_refunded') return 'is-warning'
  if (status === 'refunded') return 'is-muted'
  if (status === 'failed') return 'is-danger'
  return 'is-warning'
}

function statusLabel(status) {
  return String(status || '').replace(/_/g, ' ')
}

export default function AdminOrders() {
  const [orders, setOrders] = useState([])
  const [filter, setFilter] = useState('paid')
  const [q, setQ] = useState('')
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(true)

  async function load() {
    setError('')
    setLoading(true)
    try {
      const params = {}
      if (filter) params.status = filter
      if (q.trim()) params.q = q.trim()
      setOrders(await adminApi.orders(params))
    } catch (e) {
      setError(e.message)
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { load() }, [filter])

  return (
    <AdminPageShell
      eyebrow="Commerce"
      title="Orders"
      lead="Paid checkouts, refunds and customer collection details."
    >
      <div className="admin-toolbar-panel">
        <div className="admin-toolbar">
          <input
            value={q}
            onChange={(e) => setQ(e.target.value)}
            onKeyDown={(e) => { if (e.key === 'Enter') load() }}
            placeholder="Search order, name or email"
            className="lux-form-input admin-toolbar__search"
          />
          <button type="button" className="mc-btn mc-btn-ghost" onClick={load}>
            Search
          </button>
        </div>
        <div className="admin-filter-chips">
          {FILTERS.map(([id, label]) => (
            <button
              key={id || 'all'}
              type="button"
              onClick={() => setFilter(id)}
              className={`admin-chip ${filter === id ? 'is-active' : ''}`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {error && <p className="admin-inline-error">{error}</p>}

      <div className="admin-table-surface">
        <div className="admin-table-head" role="row">
          <span>Order</span>
          <span>Customer</span>
          <span>Total</span>
          <span>Status</span>
          <span className="admin-table-head__actions">Actions</span>
        </div>
        <div className="admin-list">
          {loading && (
            <div className="admin-panel admin-state">
              <p>Loading orders…</p>
            </div>
          )}
          {!loading && orders.map((order) => (
            <div key={order.id} className="admin-row" role="row">
              <div className="admin-row__product">
                <div className="admin-row__title" title={order.id}>{order.id}</div>
                <div className="admin-row__badge-text">
                  {order.paidAt
                    ? new Date(order.paidAt).toLocaleString('en-AU')
                    : new Date(order.createdAt).toLocaleString('en-AU')}
                </div>
              </div>
              <div className="admin-row__cell">
                <div>{order.customerName}</div>
                <div className="admin-row__badge-text">{order.customerEmail}</div>
              </div>
              <div className="admin-row__cell admin-row__cell--price">
                <span className="admin-row__price">
                  {formatMoney(order.amountTotal, order.currency)}
                </span>
                {Number(order.amountRefunded) > 0 && (
                  <div className="admin-row__badge-text">
                    Refunded {formatMoney(order.amountRefunded, order.currency)}
                  </div>
                )}
              </div>
              <div className="admin-row__cell">
                <span className={`admin-status ${statusClass(order.status)}`}>
                  {statusLabel(order.status)}
                </span>
              </div>
              <div className="admin-row__actions">
                <Link to={`/admin/orders/${order.id}`} className="admin-mini-btn">
                  View
                </Link>
              </div>
            </div>
          ))}
          {!loading && orders.length === 0 && (
            <div className="admin-panel admin-state">
              <p>No orders in this view.</p>
            </div>
          )}
        </div>
      </div>
    </AdminPageShell>
  )
}
