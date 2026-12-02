import { useState } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import ThemeToggle from '../../components/ThemeToggle'
import { useAdminAuth } from '../AuthContext'

export default function AdminLogin() {
  const { user, login } = useAdminAuth()
  const navigate = useNavigate()
  const [username, setUsername] = useState('admin')
  const [password, setPassword] = useState('')
  const [error, setError] = useState('')
  const [busy, setBusy] = useState(false)

  if (user) return <Navigate to="/admin" replace />

  async function onSubmit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await login(username, password)
      navigate('/admin', { replace: true })
    } catch (err) {
      setError(err.message || 'Login failed')
    } finally {
      setBusy(false)
    }
  }

  return (
    <div className="admin-login">
      <div className="admin-login__theme">
        <ThemeToggle />
      </div>
      <form onSubmit={onSubmit} className="admin-login__card admin-login__card--enter">
        <div className="admin-login__mark">
          <img src="/logo.jpg" alt="Motive Customs" />
        </div>
        <p className="admin-login__eyebrow">Motive Customs</p>
        <h1 className="admin-login__title">Shop Admin</h1>
        <p className="admin-login__lead">
          Manage products, sale bar and customer leads with the same premium control as the showroom.
        </p>

        <label className="lux-form-field admin-login__field">
          <span>Username</span>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            className="lux-form-input admin-login__input"
            autoComplete="username"
            name="username"
            required
          />
        </label>
        <label className="lux-form-field admin-login__field">
          <span>Password</span>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="lux-form-input admin-login__input"
            autoComplete="current-password"
            name="password"
            required
          />
        </label>
        {error && <p className="admin-login__error">{error}</p>}
        <button
          type="submit"
          disabled={busy}
          className="mc-btn mc-btn-primary admin-login__submit"
        >
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
        <a href="/" className="admin-login__back">← Back to site</a>
      </form>
    </div>
  )
}
