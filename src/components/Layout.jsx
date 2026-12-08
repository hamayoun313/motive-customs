import { useEffect, useState } from 'react'
import { Link, NavLink, Outlet, useLocation } from 'react-router-dom'
import { fetchCatalogue } from '../api'
import { useSiteContent } from '../content/ContentContext'
import CartLink from './CartLink'
import ThemeToggle from './ThemeToggle'

const nav = [
  { to: '/', label: 'Home', end: true },
  { to: '/services', label: 'Services' },
  { to: '/shop', label: 'Shop' },
  { to: '/customise', label: 'Customise' },
  { to: '/about', label: 'About' },
  { to: '/contact', label: 'Contact' },
]

function BrandMark({ className = '' }) {
  return (
    <Link to="/" className={`brand-mark ${className}`}>
      <img
        src="/images/logo.jpg"
        alt=""
        className="brand-mark__logo"
      />
      <span className="brand-mark__text">
        Motive <span>Customs</span>
      </span>
    </Link>
  )
}

export default function Layout() {
  const { site } = useSiteContent()
  const { pathname } = useLocation()
  const hideFooter = pathname.startsWith('/checkout')
  const [menuOpen, setMenuOpen] = useState(false)
  const [menuMounted, setMenuMounted] = useState(false)
  const [menuShown, setMenuShown] = useState(false)
  const [sale, setSale] = useState(null)

  useEffect(() => {
    fetchCatalogue()
      .then((data) => {
        if (data.settings?.sale?.enabled && data.settings.sale.text) {
          setSale(data.settings.sale)
        }
      })
      .catch(() => {})
  }, [])

  useEffect(() => {
    document.body.style.overflow = menuOpen ? 'hidden' : ''
    return () => { document.body.style.overflow = '' }
  }, [menuOpen])

  useEffect(() => {
    if (menuOpen) {
      setMenuMounted(true)
      return undefined
    }
    setMenuShown(false)
    if (!menuMounted) return undefined
    const reduced = window.matchMedia('(prefers-reduced-motion: reduce)').matches
    const timer = window.setTimeout(() => setMenuMounted(false), reduced ? 0 : 220)
    return () => window.clearTimeout(timer)
  }, [menuOpen, menuMounted])

  useEffect(() => {
    if (!menuOpen || !menuMounted || menuShown) return undefined
    const id = window.requestAnimationFrame(() => {
      window.requestAnimationFrame(() => setMenuShown(true))
    })
    return () => window.cancelAnimationFrame(id)
  }, [menuOpen, menuMounted, menuShown])

  return (
    <div className="flex min-h-screen flex-col bg-mc-black font-sans text-mc-ink">
      {sale && (
        <Link
          to={sale.link?.includes('shop') ? '/shop' : sale.link || '/shop'}
          className="mc-sale-bar"
        >
          <span className="sale-dot inline-block h-1.5 w-1.5 rounded-full bg-mc-on-primary" />
          <span className="line-clamp-1">{sale.text}</span>
          <span className="hidden opacity-90 sm:inline">Shop now →</span>
        </Link>
      )}

      <header className="site-header">
        <div className="page-wrap site-header__inner">
          <BrandMark className="shrink-0" />

          <nav className="site-nav" aria-label="Primary">
            {nav.map((item) => (
              <NavLink
                key={item.to}
                to={item.to}
                end={item.end}
                className={({ isActive }) =>
                  `site-nav__link ${isActive ? 'is-active' : ''}`
                }
              >
                {item.label}
              </NavLink>
            ))}
          </nav>

          <div className="site-header__actions">
            <CartLink />
            <ThemeToggle />
            <Link to="/quote" className="mc-btn mc-btn-primary site-header__cta">
              Get A Quote
            </Link>
            <button
              type="button"
              className="site-header__menu-btn"
              aria-label="Open menu"
              onClick={() => setMenuOpen(true)}
            >
              <span />
              <span />
              <span />
            </button>
          </div>
        </div>
      </header>

      {menuMounted && (
        <div
          className={`mobile-nav${menuShown ? ' is-open' : ' is-closing'}`}
          role="dialog"
          aria-modal="true"
          aria-label="Menu"
        >
          <button
            type="button"
            className="mobile-nav__scrim"
            aria-label="Close menu"
            onClick={() => setMenuOpen(false)}
          />
          <div className="mobile-nav__panel">
            <div className="mobile-nav__top">
              <BrandMark />
              <button type="button" className="mobile-nav__close" aria-label="Close menu" onClick={() => setMenuOpen(false)}>
                <span aria-hidden="true">×</span>
              </button>
            </div>
            <nav className="mobile-nav__links">
              {nav.map((item) => (
                <NavLink
                  key={item.to}
                  to={item.to}
                  end={item.end}
                  className={({ isActive }) => `mobile-nav__link${isActive ? ' is-active' : ''}`}
                  onClick={() => setMenuOpen(false)}
                >
                  {item.label}
                </NavLink>
              ))}
              <NavLink
                to="/cart"
                className={({ isActive }) => `mobile-nav__link${isActive ? ' is-active' : ''}`}
                onClick={() => setMenuOpen(false)}
              >
                Bag
              </NavLink>
            </nav>
            <Link to="/quote" className="mc-btn mc-btn-primary mobile-nav__quote" onClick={() => setMenuOpen(false)}>
              Get A Quote
            </Link>
            <div className="mobile-nav__theme">
              <ThemeToggle />
            </div>
          </div>
        </div>
      )}

      <main className="flex-1">
        <Outlet />
      </main>

      {!hideFooter && (
        <footer className="site-footer">
          <div className="page-wrap">
            <div className="site-footer__panel">
              <div className="site-footer__grid">
                <div className="site-footer__brand">
                  <BrandMark className="mb-5" />
                  <p>{site.footerBlurb}</p>
                </div>
                <div>
                  <h5 className="site-footer__heading">Company</h5>
                  <ul className="site-footer__list">
                    <li><Link to="/about">About Us</Link></li>
                    <li><Link to="/services">Services</Link></li>
                    <li><Link to="/shop">Shop</Link></li>
                    <li><Link to="/contact">Contact</Link></li>
                  </ul>
                </div>
                <div>
                  <h5 className="site-footer__heading">Services</h5>
                  <ul className="site-footer__list">
                    {(site.serviceLabels || []).map((label) => (
                      <li key={label}><Link to="/services">{label}</Link></li>
                    ))}
                  </ul>
                </div>
                <div>
                  <h5 className="site-footer__heading">Contact</h5>
                  <ul className="site-footer__list">
                    <li>{site.address}</li>
                    <li><a href={site.phoneHref || `tel:${site.phone}`}>{site.phone}</a></li>
                    <li className="break-all"><a href={`mailto:${site.email}`}>{site.email}</a></li>
                  </ul>
                </div>
              </div>
              <div className="site-footer__bottom">
                © {new Date().getFullYear()} {site.businessName || 'Motive Customs'}. All rights reserved.
              </div>
            </div>
          </div>
        </footer>
      )}
    </div>
  )
}
