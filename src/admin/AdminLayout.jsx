import { useState } from 'react'
import { NavLink, Navigate, Outlet } from 'react-router-dom'
import ThemeToggle from '../components/ThemeToggle'
import { useAdminAuth } from './AuthContext'

const links = [
  { to: '/manage', end: true, label: 'Dashboard', hint: 'Overview' },
  { to: '/manage/products', label: 'Products', hint: 'Catalogue' },
  { to: '/manage/leads', label: 'Leads', hint: 'Enquiries' },
  { to: '/manage/settings', label: 'Sale & Settings', hint: 'Controls' },
]

export default function AdminLayout() {
  const { user, booting, logout } = useAdminAuth()
  const [navOpen, setNavOpen] = useState(false)

  if (booting) {
    return <div className="admin-boot">Loading admin…</div>
  }

  if (!user) return <Navigate to="/manage/login" replace />

  return (
    <div className="admin-app">
      <div className="admin-frame">
        <aside className={`admin-sidebar mc-shell ${navOpen ? 'is-open' : ''}`}>
          <div className="admin-sidebar__brand">
            <img src="/logo.jpg" alt="" className="admin-sidebar__logo" />
            <div>
              <div className="admin-brand">Motive <span>Admin</span></div>
              <p className="admin-sidebar__sub">Shop control room</p>
            </div>
          </div>

          <nav className="admin-sidebar__nav">
            {links.map((l) => (
              <NavLink
                key={l.to}
                to={l.to}
                end={l.end}
                className={({ isActive }) => `admin-nav-link ${isActive ? 'is-active' : ''}`}
                onClick={() => setNavOpen(false)}
              >
                <span className="admin-nav-link__label">{l.label}</span>
                <span className="admin-nav-link__hint">{l.hint}</span>
              </NavLink>
            ))}
          </nav>

          <div className="admin-sidebar__foot">
            <div className="admin-sidebar__user">
              <span className="admin-sidebar__user-label">Signed in</span>
              <span className="admin-sidebar__user-name">{user.username}</span>
            </div>
            <div className="admin-sidebar__tools">
              <ThemeToggle />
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
          <header className="admin-mobile-bar mc-shell">
            <button
              type="button"
              className="admin-mini-btn"
              onClick={() => setNavOpen(true)}
            >
              Menu
            </button>
            <div className="admin-brand">Motive <span>Admin</span></div>
            <ThemeToggle />
          </header>
          <main className="admin-main">
            <Outlet />
          </main>
        </div>
      </div>
    </div>
  )
}
