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

  if (user) return <Navigate to="/manage" replace />

  async function onSubmit(e) {
    e.preventDefault()
    setBusy(true)
    setError('')
    try {
      await login(username, password)
      navigate('/manage', { replace: true })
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
      <form onSubmit={onSubmit} className="mc-shell admin-login__card">
        <div className="admin-login__mark">
          <img src="/logo.jpg" alt="Motive Customs" />
        </div>
        <p className="eyebrow">Motive Customs</p>
        <h1>Shop Admin</h1>
        <p>Manage products, sale bar and customer leads with the same premium control as the showroom.</p>

        <label className="lux-field mt-8">
          <span>Username</span>
          <input
            value={username}
            onChange={(e) => setUsername(e.target.value)}
            className="mc-input"
            autoComplete="username"
            required
          />
        </label>
        <label className="lux-field mt-4">
          <span>Password</span>
          <input
            type="password"
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            className="mc-input"
            autoComplete="current-password"
            required
          />
        </label>
        {error && <p className="mt-4 text-sm text-mc-danger">{error}</p>}
        <button
          type="submit"
          disabled={busy}
          className="mc-btn mc-btn-primary mt-6 w-full disabled:opacity-60"
        >
          {busy ? 'Signing in…' : 'Sign in'}
        </button>
        <a href="/" className="admin-login__back">← Back to site</a>
      </form>
    </div>
  )
}
