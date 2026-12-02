import { useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { createLead } from '../api'
import { useSiteContent } from '../content/ContentContext'

export default function Quote() {
  const { quote } = useSiteContent()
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
    <div className="quote-page">
      <section className="quote-hero">
        <div className="page-wrap">
          <div className="quote-hero__shell">
            <div className="quote-hero__inner mc-lux-readability hero-enter">
              <p className="quote-hero__eyebrow hero-enter__item" style={{ '--hero-delay': '0ms' }}>{quote.eyebrow}</p>
              <h1 className="quote-hero__title hero-enter__item" style={{ '--hero-delay': '60ms' }}>{quote.title}</h1>
              <p className="quote-hero__lead hero-enter__item" style={{ '--hero-delay': '120ms' }}>
                {quote.lead}
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="quote-main">
        <div className="page-wrap quote-workspace-wrap">
          <div className="quote-workspace">
            <div className="quote-workspace__inner">
              {status === 'ok' ? (
                <p className="quote-success">
                  Thanks — your quote request is in. We&apos;ll be in touch soon.
                </p>
              ) : (
                <form className="quote-form" onSubmit={onSubmit}>
                  <label className="lux-form-field">
                    <span>Name *</span>
                    <input name="name" required className="lux-form-input" />
                  </label>

                  <div className="quote-form__row">
                    <label className="lux-form-field">
                      <span>Email *</span>
                      <input name="email" type="email" required className="lux-form-input" />
                    </label>
                    <label className="lux-form-field">
                      <span>Phone</span>
                      <input name="phone" className="lux-form-input" />
                    </label>
                  </div>

                  <label className="lux-form-field">
                    <span>Vehicle</span>
                    <input
                      name="vehicle"
                      placeholder="e.g. 2021 Ford Ranger Raptor"
                      className="lux-form-input"
                    />
                  </label>

                  <label className="lux-form-field">
                    <span>Service</span>
                    <select name="service" defaultValue={service || ''} className="lux-form-input">
                      <option value="">Select…</option>
                      <option value="lighting">Lighting</option>
                      <option value="body-kits">Body Kits</option>
                      <option value="wraps">Decals & Graphics</option>
                      <option value="calipers">Caliper Painting</option>
                      <option value="exhaust">Exhaust</option>
                      <option value="product-inquiry">Product inquiry</option>
                    </select>
                  </label>

                  <label className="lux-form-field">
                    <span>Details *</span>
                    <textarea
                      name="message"
                      required
                      rows={5}
                      defaultValue={product ? `I'm interested in: ${product}` : ''}
                      className="lux-form-input lux-form-input--area"
                    />
                  </label>

                  {error && <p className="quote-error">{error}</p>}

                  <button
                    type="submit"
                    disabled={status === 'sending'}
                    className="mc-btn mc-btn-primary quote-form__submit"
                  >
                    {status === 'sending' ? 'Sending…' : (quote.button || 'Request Quote')}
                  </button>
                </form>
              )}
            </div>
          </div>
        </div>
      </section>
    </div>
  )
}
