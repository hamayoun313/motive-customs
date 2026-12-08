import { Link, Outlet } from 'react-router-dom'
import ThemeToggle from './ThemeToggle'

function LockIcon() {
  return (
    <svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" strokeWidth="1.7" aria-hidden="true">
      <rect x="5" y="11" width="14" height="10" rx="2" />
      <path d="M8 11V8a4 4 0 018 0v3" />
    </svg>
  )
}

export default function CheckoutLayout() {
  return (
    <div className="checkout-shell">
      <header className="checkout-topbar">
        <div className="checkout-topbar__inner">
          <Link to="/" className="checkout-topbar__brand" aria-label="Motive Customs home">
            <img src="/images/logo.jpg" alt="" className="checkout-topbar__logo" />
            <span>
              Motive <em>Customs</em>
            </span>
          </Link>

          <div className="checkout-topbar__secure">
            <LockIcon />
            <span>Secure checkout</span>
          </div>

          <div className="checkout-topbar__actions">
            <Link to="/cart" className="checkout-topbar__back">
              ← Back to bag
            </Link>
            <ThemeToggle />
          </div>
        </div>
      </header>

      <main className="checkout-shell__main">
        <Outlet />
      </main>

      <footer className="checkout-shell__footer">
        <p>Encrypted payment processing · Powered by Stripe</p>
        <p>
          Need assistance?{' '}
          <a href="mailto:motivecustomas@gmail.com">Contact our team</a>
        </p>
      </footer>
    </div>
  )
}
