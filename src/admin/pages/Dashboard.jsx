import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import AdminPageShell from '../components/AdminPageShell'
import { adminApi } from '../api'

export default function AdminDashboard() {
  const [stats, setStats] = useState(null)
  const [error, setError] = useState('')

  useEffect(() => {
    adminApi.dashboard()
      .then(setStats)
      .catch((e) => setError(e.message))
  }, [])

  if (error) {
    return (
      <AdminPageShell eyebrow="Admin" title="Dashboard" lead="Overview unavailable.">
        <div className="mc-shell admin-panel">
          <p className="text-mc-danger">{error}</p>
        </div>
      </AdminPageShell>
    )
  }

  if (!stats) {
    return (
      <AdminPageShell eyebrow="Admin" title="Dashboard" lead="Loading overview…">
        <div className="mc-shell admin-panel">
          <p className="text-mc-muted">Loading…</p>
        </div>
      </AdminPageShell>
    )
  }

  const cards = [
    { label: 'Products', value: stats.products, to: '/manage/products', note: 'In catalogue' },
    { label: 'Visible in shop', value: stats.visible_products, to: '/manage/products', note: 'Live on site' },
    { label: 'Open leads', value: stats.leads_open, to: '/manage/leads', note: 'Awaiting reply' },
    { label: 'Sale bar', value: stats.sale_enabled ? 'ON' : 'OFF', to: '/manage/settings', note: 'Site-wide banner' },
  ]

  return (
    <AdminPageShell
      eyebrow="Admin"
      title="Dashboard"
      lead="Overview of the Motive Customs catalogue and enquiries."
      actions={(
        <>
          <Link to="/manage/products/new" className="mc-btn mc-btn-primary">+ Add product</Link>
          <Link to="/manage/leads" className="mc-btn mc-btn-ghost">Review leads</Link>
        </>
      )}
    >
      <div className="admin-stats">
        {cards.map((c) => (
          <Link key={c.label} to={c.to} className="mc-shell admin-stat">
            <div className="admin-stat__label">{c.label}</div>
            <div className="admin-stat__value">{c.value}</div>
            <div className="admin-stat__note">{c.note}</div>
          </Link>
        ))}
      </div>

      <div className="admin-quick mc-shell">
        <div>
          <p className="eyebrow">Quick actions</p>
          <h2 className="admin-quick__title">Keep the shop floor moving.</h2>
          <p className="admin-quick__text">Update products, clear leads, or tune the sale bar without leaving this panel.</p>
        </div>
        <div className="admin-actions" style={{ marginTop: 0 }}>
          <Link to="/manage/products" className="mc-btn mc-btn-ghost">Manage products</Link>
          <Link to="/manage/settings" className="mc-btn mc-btn-ghost">Sale settings</Link>
        </div>
      </div>
    </AdminPageShell>
  )
}
