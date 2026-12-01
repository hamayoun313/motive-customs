import { useEffect, useState } from 'react'
import AdminPageShell from '../components/AdminPageShell'
import { adminApi } from '../api'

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
          saleLink: settings.saleLink || '/shop',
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
      const saved = await adminApi.updateSettings(form)
      setForm({
        currency: saved.currency,
        saleEnabled: saved.saleEnabled,
        saleText: saved.saleText,
        saleLink: saved.saleLink,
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
        <form onSubmit={saveSettings} className="mc-shell admin-panel lux-form" style={{ marginTop: 0, maxWidth: 'none' }}>
          <h2>Sale bar</h2>
          <label className="admin-check">
            <input
              type="checkbox"
              checked={form.saleEnabled}
              onChange={(e) => setForm({ ...form, saleEnabled: e.target.checked })}
            />
            Show sale bar on every page
          </label>
          <label className="lux-field">
            <span>Bar text</span>
            <input
              value={form.saleText}
              onChange={(e) => setForm({ ...form, saleText: e.target.value })}
              className="mc-input"
              maxLength={90}
            />
          </label>
          <label className="lux-field">
            <span>Bar link</span>
            <input
              value={form.saleLink}
              onChange={(e) => setForm({ ...form, saleLink: e.target.value })}
              className="mc-input"
            />
          </label>
          <label className="lux-field">
            <span>Currency</span>
            <input
              value={form.currency}
              onChange={(e) => setForm({ ...form, currency: e.target.value })}
              className="mc-input max-w-[120px]"
            />
          </label>
          {form.saleEnabled && form.saleText && (
            <div className="mc-sale-bar rounded-[var(--mc-radius-sm)]">
              {form.saleText}
            </div>
          )}
          <button type="submit" className="mc-btn mc-btn-primary">
            Save settings
          </button>
        </form>

        <div className="mc-shell admin-panel lux-form" style={{ marginTop: 0, maxWidth: 'none' }}>
          <h2>Bulk sale prices</h2>
          <p className="text-sm text-mc-muted" style={{ marginTop: '-0.35rem' }}>
            Sets sale price from the normal price. Only use a crossed-out price you have genuinely charged.
          </p>
          <div className="lux-form__row">
            <label className="lux-field">
              <span>Percent</span>
              <input
                type="number"
                min="1"
                max="90"
                value={percent}
                onChange={(e) => setPercent(e.target.value)}
                className="mc-input"
              />
            </label>
            <label className="lux-field">
              <span>Category</span>
              <select value={category} onChange={(e) => setCategory(e.target.value)} className="mc-input">
                <option value="">All categories</option>
                {categories.map((c) => (
                  <option key={c.slug} value={c.slug}>{c.label}</option>
                ))}
              </select>
            </label>
          </div>
          <div className="admin-actions" style={{ marginTop: 0 }}>
            <button type="button" onClick={applySale} className="mc-btn mc-btn-primary">
              Apply sale %
            </button>
            <button type="button" onClick={clearSale} className="mc-btn mc-btn-ghost">
              Clear sale prices
            </button>
          </div>
        </div>
      </div>

      {msg && <p className="mt-4 text-sm text-mc-accent">{msg}</p>}
      {error && <p className="mt-4 text-sm text-mc-danger">{error}</p>}
    </AdminPageShell>
  )
}
