import { useState } from 'react'
import { createLead } from '../api'
import PageShell from '../components/PageShell'

export default function Contact() {
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState('')

  async function onSubmit(e) {
    e.preventDefault()
    setStatus('sending')
    setError('')
    const form = new FormData(e.target)
    try {
      await createLead({
        source: 'contact',
        name: form.get('name'),
        email: form.get('email'),
        phone: form.get('phone') || '',
        message: form.get('message') || '',
        payload: {},
      })
      setStatus('ok')
    } catch (err) {
      setStatus('idle')
      setError(err.message || 'Could not send. Is the API running?')
    }
  }

  return (
    <PageShell
      crumb="Contact"
      eyebrow="Contact"
      title="Come see the shop, or send us a message."
      lead="Walk-ins welcome during shop hours — or reach out below and we'll respond within one business day."
    >
      <section className="lux-section">
        <div className="page-wrap">
          <div className="lux-contact-grid">
            <div className="mc-shell lux-section__shell">
              <p className="eyebrow">Get In Touch</p>
              <h2 className="lux-panel-title">Shop Information</h2>
              <dl className="lux-info-list">
                <div>
                  <dt>Address</dt>
                  <dd>21 Ingrid Street, Dandenong VIC 3175</dd>
                </div>
                <div>
                  <dt>Phone</dt>
                  <dd><a href="tel:+61469821658">0469 821 658</a></dd>
                </div>
                <div>
                  <dt>Email</dt>
                  <dd className="break-all"><a href="mailto:mehdibabayi2001@gmail.com">mehdibabayi2001@gmail.com</a></dd>
                </div>
                <div>
                  <dt>Hours</dt>
                  <dd>In-Person: 6:00 AM – 6:00 PM, Every Day<br />Online: Open 24/7</dd>
                </div>
              </dl>
              <div className="lux-map">
                <iframe
                  title="Motive Customs map"
                  src="https://www.google.com/maps?q=21+Ingrid+Street,+Dandenong+VIC+3175&output=embed"
                  loading="lazy"
                />
              </div>
            </div>

            <div className="mc-shell lux-section__shell">
              <p className="eyebrow">Send A Message</p>
              <h2 className="lux-panel-title">We&apos;ll get back to you fast.</h2>
              {status === 'ok' ? (
                <p className="mt-6 text-sm text-mc-muted">Thanks — your message is in. We&apos;ll reply within one business day.</p>
              ) : (
                <form className="lux-form" onSubmit={onSubmit}>
                  <label className="lux-field">
                    <span>Name *</span>
                    <input name="name" required className="mc-input" />
                  </label>
                  <label className="lux-field">
                    <span>Email *</span>
                    <input name="email" type="email" required className="mc-input" />
                  </label>
                  <label className="lux-field">
                    <span>Phone</span>
                    <input name="phone" className="mc-input" />
                  </label>
                  <label className="lux-field">
                    <span>Message *</span>
                    <textarea name="message" required rows={5} className="mc-input" />
                  </label>
                  {error && <p className="text-sm text-mc-danger">{error}</p>}
                  <button type="submit" disabled={status === 'sending'} className="mc-btn mc-btn-primary w-full sm:w-auto disabled:opacity-60">
                    {status === 'sending' ? 'Sending…' : 'Send Message'}
                  </button>
                </form>
              )}
            </div>
          </div>
        </div>
      </section>
    </PageShell>
  )
}
