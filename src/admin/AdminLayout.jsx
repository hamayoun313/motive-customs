import { useEffect, useState } from 'react'
import { NavLink, Navigate, Outlet, useLocation } from 'react-router-dom'
import ThemeToggle from '../components/ThemeToggle'
import { useAdminAuth } from './AuthContext'

const links = [
  {
    to: '/admin',
    end: true,
    label: 'Dashboard',
    hint: 'Overview',
    icon: (
      <svg viewBox="0 0 20 20" width="20" height="20" fill="none" aria-hidden="true">
        <path d="M3.5 3.5h5.5v5.5H3.5V3.5Zm7.5 0H16.5v8H11V3.5ZM3.5 11H9v5.5H3.5V11Zm7.5 2.5H16.5V16.5H11v-3Z" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
      </svg>
    ),
  },
  {
    to: '/admin/products',
    label: 'Products',
    hint: 'Catalogue',
    icon: (
      <svg viewBox="0 0 20 20" width="20" height="20" fill="none" aria-hidden="true">
        <path d="M4 5.5h12v10.5H4V5.5Z" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
        <path d="M7 5.5V4.2a3 3 0 0 1 6 0v1.3" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    ),
  },
  {
    to: '/admin/orders',
    label: 'Orders',
    hint: 'Payments',
    icon: (
      <svg viewBox="0 0 20 20" width="20" height="20" fill="none" aria-hidden="true">
        <rect x="3.5" y="5" width="13" height="10" rx="1.5" stroke="currentColor" strokeWidth="1.4" />
        <path d="M3.5 8.5h13M7 12h3" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    ),
  },
  {
    to: '/admin/leads',
    label: 'Leads',
    hint: 'Enquiries',
    icon: (
      <svg viewBox="0 0 20 20" width="20" height="20" fill="none" aria-hidden="true">
        <path d="M3.5 5.5h13v9.5H3.5V5.5Z" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
        <path d="m4.2 6.2 5.8 4.4 5.8-4.4" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
  },
  {
    to: '/admin/content',
    label: 'Site Content',
    hint: 'Pages & copy',
    icon: (
      <svg viewBox="0 0 20 20" width="20" height="20" fill="none" aria-hidden="true">
        <path d="M5 3.5h10v13H5V3.5Z" stroke="currentColor" strokeWidth="1.4" strokeLinejoin="round" />
        <path d="M7.5 7h5M7.5 10h5M7.5 13h3.2" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    ),
  },
  {
    to: '/admin/settings',
    label: 'Sale & Settings',
    hint: 'Controls',
    icon: (
      <svg viewBox="0 0 20 20" width="20" height="20" fill="none" aria-hidden="true">
        <circle cx="10" cy="10" r="2.4" stroke="currentColor" strokeWidth="1.4" />
        <path d="M10 3.2v1.6M10 15.2v1.6M3.2 10h1.6M15.2 10h1.6M5.2 5.2l1.1 1.1M13.7 13.7l1.1 1.1M14.8 5.2l-1.1 1.1M6.3 13.7l-1.1 1.1" stroke="currentColor" strokeWidth="1.4" strokeLinecap="round" />
      </svg>
    ),
  },
]

const titles = {
  '/admin': 'Dashboard',
  '/admin/products': 'Products',
  '/admin/orders': 'Orders',
  '/admin/leads': 'Leads',
  '/admin/content': 'Site Content',
  '/admin/settings': 'Sale & Settings',
}

export default function AdminLayout() {
  const { user, booting, logout } = useAdminAuth()
  const [navOpen, setNavOpen] = useState(false)
  const location = useLocation()

  useEffect(() => {
    document.body.style.overflow = navOpen ? 'hidden' : ''
    return () => { document.body.style.overflow = '' }
  }, [navOpen])

  if (booting) {
    return <div className="admin-boot">Loading admin…</div>
  }

  if (!user) return <Navigate to="/admin/login" replace />

  const pageTitle = location.pathname.startsWith('/admin/products/')
    ? (location.pathname.endsWith('/new') ? 'Add product' : 'Edit product')
    : location.pathname.match(/^\/admin\/orders\/[^/]+$/)
      ? 'Order detail'
      : (titles[location.pathname] || 'Admin')

  return (
    <div className="admin-app">
      <div className="admin-frame">
        <aside className={`admin-sidebar${navOpen ? ' is-open' : ''}`}>
          <div className="admin-sidebar__brand">
            <img src="/logo.jpg" alt="" className="admin-sidebar__logo" />
            <div>
              <div className="admin-brand">Motive Customs</div>
              <p className="admin-sidebar__sub">Admin</p>
            </div>
            <button
              type="button"
              className="admin-sidebar__close"
              aria-label="Close menu"
              onClick={() => setNavOpen(false)}
            >
              ×
            </button>
          </div>

          <nav className="admin-sidebar__nav" aria-label="Admin">
            {links.map((l) => (
              <NavLink
                key={l.to}
                to={l.to}
                end={l.end}
                className={({ isActive }) => `admin-nav-link${isActive ? ' is-active' : ''}`}
                onClick={() => setNavOpen(false)}
              >
                <span className="admin-nav-link__icon">{l.icon}</span>
                <span className="admin-nav-link__copy">
                  <span className="admin-nav-link__label">{l.label}</span>
                  <span className="admin-nav-link__hint">{l.hint}</span>
                </span>
              </NavLink>
            ))}
          </nav>

          <div className="admin-sidebar__foot">
            <div className="admin-sidebar__user">
              <span className="admin-sidebar__user-label">Signed in</span>
              <span className="admin-sidebar__user-name">{user.username}</span>
            </div>
            <div className="admin-sidebar__tools">
              <a href="/" className="admin-mini-btn">View site</a>
              <button type="button" onClick={logout} className="admin-mini-btn">
                Sign out
              </button>
            </div>
          </div>
        </aside>

        {navOpen && (
          <button
            type="button"
            className="admin-backdrop"
            aria-label="Close menu"
            onClick={() => setNavOpen(false)}
          />
        )}

        <div className="admin-content">
          <header className="admin-topbar">
            <div className="admin-topbar__left">
              <button
                type="button"
                className="admin-mini-btn admin-topbar__menu"
                aria-label="Open admin menu"
                aria-expanded={navOpen}
                onClick={() => setNavOpen(true)}
              >
                Menu
              </button>
              <div>
                <p className="admin-topbar__eyebrow">Administration</p>
                <p className="admin-topbar__title">{pageTitle}</p>
              </div>
            </div>
            <div className="admin-topbar__right">
              <span className="admin-topbar__user">{user.username}</span>
              <ThemeToggle />
            </div>
          </header>
          <main className="admin-main">
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  )
}
