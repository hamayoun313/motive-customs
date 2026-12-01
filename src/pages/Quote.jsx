import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { createLead } from '../api'
import PageShell from '../components/PageShell'

export default function Quote() {
  const [params] = useSearchParams()
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState('')
  const product = params.get('product') || ''
  const service = params.get('service') || ''

  async function onSubmit(e) {
    e.preventDefault()
    setStatus('sending')
    setError('')
    const form = new FormData(e.target)
    try {
      await createLead({
        source: product ? 'product-inquiry' : 'quote',
        name: form.get('name'),
        email: form.get('email'),
        phone: form.get('phone') || '',
        message: form.get('message') || '',
        payload: {
          service: form.get('service') || service,
          vehicle: form.get('vehicle') || '',
          product: product || '',
        },
      })
      setStatus('ok')
    } catch (err) {
      setStatus('idle')
      setError(err.message || 'Could not send quote request.')
    }
  }

  return (
    <PageShell
      crumb="Quote"
      eyebrow="Quote"
      title="Get your custom quote."
      lead="Tell us what you want done — we usually reply within 48 hours with an itemised AUD quote."
    >
      <section className="lux-section">
        <div className="page-wrap lux-narrow">
          <div className="mc-shell lux-section__shell">
            {status === 'ok' ? (
              <p className="text-sm text-mc-muted">Thanks — your quote request is in. We&apos;ll be in touch soon.</p>
            ) : (
              <form className="lux-form" onSubmit={onSubmit}>
                <label className="lux-field">
                  <span>Name *</span>
                  <input name="name" required className="mc-input" />
                </label>
                <div className="lux-form__row">
                  <label className="lux-field">
                    <span>Email *</span>
                    <input name="email" type="email" required className="mc-input" />
                  </label>
                  <label className="lux-field">
                    <span>Phone</span>
                    <input name="phone" className="mc-input" />
                  </label>
                </div>
                <label className="lux-field">
                  <span>Vehicle</span>
                  <input name="vehicle" placeholder="e.g. 2021 Ford Ranger Raptor" className="mc-input" />
                </label>
                <label className="lux-field">
                  <span>Service</span>
                  <select name="service" defaultValue={service || ''} className="mc-input">
                    <option value="">Select…</option>
                    <option value="lighting">Lighting</option>
                    <option value="body-kits">Body Kits</option>
                    <option value="wraps">Decals & Graphics</option>
                    <option value="calipers">Caliper Painting</option>
                    <option value="exhaust">Exhaust</option>
                    <option value="product-inquiry">Product inquiry</option>
                  </select>
                </label>
                <label className="lux-field">
                  <span>Details *</span>
                  <textarea
                    name="message"
                    required
                    rows={5}
                    defaultValue={product ? `I'm interested in: ${product}` : ''}
                    className="mc-input"
                  />
                </label>
                {error && <p className="text-sm text-mc-danger">{error}</p>}
                <button type="submit" disabled={status === 'sending'} className="mc-btn mc-btn-primary w-full disabled:opacity-60 sm:w-auto">
                  {status === 'sending' ? 'Sending…' : 'Request Quote'}
                </button>
              </form>
            )}
          </div>
        </div>
      </section>
    </PageShell>
  )
}
