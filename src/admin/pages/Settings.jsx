import { useEffect, useState } from 'react'
import AdminPageShell from '../components/AdminPageShell'
import { adminApi } from '../api'

/** Map obsolete static HTML shop paths to the React /shop route in local form state only. */
function normalizeSaleLink(link) {
  const raw = (link || '').trim()
  if (!raw) return '/shop'
  const lowered = raw.toLowerCase()
  if (
    lowered === 'shop.html'
    || lowered === '/shop.html'
    || lowered === './shop.html'
    || lowered === 'shop'
  ) {
    return '/shop'
  }
  return raw
}

export default function AdminSettings() {
  const [form, setForm] = useState({
    currency: 'AUD',
    saleEnabled: false,
    saleText: '',
    saleLink: '/shop',
  })
  const [percent, setPercent] = useState(15)
  const [category, setCategory] = useState('')
  const [categories, setCategories] = useState([])
  const [msg, setMsg] = useState('')
  const [error, setError] = useState('')

  useEffect(() => {
    Promise.all([adminApi.settings(), adminApi.categories()])
      .then(([settings, cats]) => {
        setForm({
          currency: settings.currency || 'AUD',
          saleEnabled: !!settings.saleEnabled,
          saleText: settings.saleText || '',
          saleLink: normalizeSaleLink(settings.saleLink || '/shop'),
        })
        setCategories(cats)
      })
      .catch((e) => setError(e.message))
  }, [])

  async function saveSettings(e) {
    e.preventDefault()
    setMsg('')
    setError('')
    try {
      const payload = {
        ...form,
        saleLink: normalizeSaleLink(form.saleLink),
      }
      const saved = await adminApi.updateSettings(payload)
      setForm({
        currency: saved.currency,
        saleEnabled: saved.saleEnabled,
        saleText: saved.saleText,
        saleLink: normalizeSaleLink(saved.saleLink),
      })
      setMsg('Settings saved.')
    } catch (err) {
      setError(err.message)
    }
  }

  async function applySale() {
    setMsg('')
    setError('')
    try {
      const res = await adminApi.bulkSale({
        action: 'apply',
        percent,
        category: category || undefined,
      })
      setMsg(`Applied ${percent}% sale to ${res.updated} product(s).`)
    } catch (err) {
      setError(err.message)
    }
  }

  async function clearSale() {
    setMsg('')
    setError('')
    try {
      const res = await adminApi.bulkSale({ action: 'clear', category: category || undefined })
      setMsg(`Cleared sale prices on ${res.updated} product(s).`)
    } catch (err) {
      setError(err.message)
    }
  }

  return (
    <AdminPageShell
      eyebrow="Controls"
      title="Sale & Settings"
      lead="Control the site-wide sale bar and bulk discount prices."
    >
      <div className="admin-settings-grid">
        <form onSubmit={saveSettings} className="admin-form-panel">
          <h2 className="admin-form-panel__title">Sale bar</h2>
          <label className="admin-switch-row">
            <span className="admin-switch-row__label">Show sale bar on every page</span>
            <span className="admin-switch">
              <input
                type="checkbox"
                checked={form.saleEnabled}
                onChange={(e) => setForm({ ...form, saleEnabled: e.target.checked })}
              />
              <span className="admin-switch__thumb" aria-hidden="true" />
            </span>
          </label>
          <label className="lux-form-field">
            <span>Bar text</span>
            <input
              value={form.saleText}
              onChange={(e) => setForm({ ...form, saleText: e.target.value })}
              className="lux-form-input"
              maxLength={90}
            />
          </label>
          <label className="lux-form-field">
            <span>Bar link</span>
            <input
              value={form.saleLink}
              onChange={(e) => setForm({ ...form, saleLink: e.target.value })}
              className="lux-form-input"
            />
          </label>
          <label className="lux-form-field">
            <span>Currency</span>
            <input
              value={form.currency}
              onChange={(e) => setForm({ ...form, currency: e.target.value })}
              className="lux-form-input admin-input--narrow"
            />
          </label>
          {form.saleEnabled && form.saleText && (
            <div className="admin-sale-preview">
              {form.saleText}
            </div>
          )}
          <div className="admin-form-actions">
            <button type="submit" className="mc-btn mc-btn-primary">
              Save settings
            </button>
          </div>
        </form>

        <div className="admin-form-panel">
          <h2 className="admin-form-panel__title">Bulk sale prices</h2>
          <p className="admin-form-panel__lead">
            Sets sale price from the normal price. Only use a crossed-out price you have genuinely charged.
          </p>
          <div className="lux-form__row">
            <label className="lux-form-field">
              <span>Percent</span>
              <input
                type="number"
                min="1"
                max="90"
                value={percent}
                onChange={(e) => setPercent(e.target.value)}
                className="lux-form-input"
              />
            </label>
            <label className="lux-form-field">
              <span>Category</span>
              <select value={category} onChange={(e) => setCategory(e.target.value)} className="lux-form-input">
                <option value="">All categories</option>
                {categories.map((c) => (
                  <option key={c.slug} value={c.slug}>{c.label}</option>
                ))}
              </select>
            </label>
          </div>
          <div className="admin-form-actions">
            <button type="button" onClick={applySale} className="mc-btn mc-btn-primary">
              Apply sale %
            </button>
            <button type="button" onClick={clearSale} className="mc-btn mc-btn-ghost">
              Clear sale prices
            </button>
          </div>
        </div>
      </div>

      {msg && <p className="admin-inline-success">{msg}</p>}
      {error && <p className="admin-inline-error">{error}</p>}
    </AdminPageShell>
  )
}
