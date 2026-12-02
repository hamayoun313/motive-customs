import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import AdminPageShell from '../components/AdminPageShell'
import { adminApi } from '../api'

const icons = {
  products: (
    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" aria-hidden="true">
      <path d="M12 3.2 3.8 7.2v9.6L12 20.8l8.2-4V7.2L12 3.2Z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
      <path d="M3.8 7.2 12 11.2l8.2-4M12 11.2V20.8" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  eye: (
    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" aria-hidden="true">
      <path d="M2.8 12s3.4-6.2 9.2-6.2S21.2 12 21.2 12s-3.4 6.2-9.2 6.2S2.8 12 2.8 12Z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
      <circle cx="12" cy="12" r="2.6" stroke="currentColor" strokeWidth="1.7" />
    </svg>
  ),
  mail: (
    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" aria-hidden="true">
      <rect x="3.2" y="5.5" width="17.6" height="13" rx="2" stroke="currentColor" strokeWidth="1.7" />
      <path d="m4.2 7 7.8 6.2L19.8 7" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  ),
  tag: (
    <svg viewBox="0 0 24 24" width="22" height="22" fill="none" aria-hidden="true">
      <path d="M3.5 12.2V4.8A1.3 1.3 0 0 1 4.8 3.5h7.4c.35 0 .68.14.93.39l7 7a1.3 1.3 0 0 1 0 1.84l-7.4 7.4a1.3 1.3 0 0 1-1.84 0l-7-7A1.3 1.3 0 0 1 3.5 12.2Z" stroke="currentColor" strokeWidth="1.7" strokeLinejoin="round" />
      <circle cx="8.2" cy="8.2" r="1.15" fill="currentColor" />
    </svg>
  ),
}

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
        <div className="admin-panel admin-state admin-state--error">
          <p>{error}</p>
        </div>
      </AdminPageShell>
    )
  }

  if (!stats) {
    return (
      <AdminPageShell eyebrow="Admin" title="Dashboard" lead="Loading overview…">
        <div className="admin-panel admin-state">
          <p>Loading…</p>
        </div>
      </AdminPageShell>
    )
  }

  const cards = [
    { label: 'Products', value: stats.products, to: '/admin/products', note: 'In catalogue', icon: icons.products },
    { label: 'Visible in shop', value: stats.visible_products, to: '/admin/products', note: 'Live on site', icon: icons.eye },
    { label: 'Open leads', value: stats.leads_open, to: '/admin/leads', note: 'Awaiting reply', icon: icons.mail },
    { label: 'Sale bar', value: stats.sale_enabled ? 'ON' : 'OFF', to: '/admin/settings', note: 'Site-wide banner', icon: icons.tag },
  ]

  return (
    <AdminPageShell
      eyebrow="Admin"
      title="Dashboard"
      lead="Overview of the Motive Customs catalogue and enquiries."
      actions={(
        <>
          <Link to="/admin/products/new" className="mc-btn mc-btn-primary">+ Add product</Link>
          <Link to="/admin/leads" className="mc-btn mc-btn-ghost">Review leads</Link>
        </>
      )}
    >
      <div className="admin-stats admin-stats--enter">
        {cards.map((c) => (
          <Link key={c.label} to={c.to} className="admin-stat admin-stat--enter">
            <div className="admin-stat__top">
              <div className="admin-stat__icon">{c.icon}</div>
              <div className="admin-stat__label">{c.label}</div>
            </div>
            <div className="admin-stat__value">{c.value}</div>
            <div className="admin-stat__note">{c.note}</div>
          </Link>
        ))}
      </div>

      <div className="admin-quick">
        <div>
          <p className="admin-quick__eyebrow">Quick actions</p>
          <h2 className="admin-quick__title">Keep the shop floor moving.</h2>
          <p className="admin-quick__text">Update products, clear leads, or tune the sale bar without leaving this panel.</p>
        </div>
        <div className="admin-actions">
          <Link to="/admin/products" className="mc-btn mc-btn-ghost">Manage products</Link>
          <Link to="/admin/settings" className="mc-btn mc-btn-ghost">Sale settings</Link>
        </div>
      </div>
    </AdminPageShell>
  )
}
