import { useState } from 'react'
import { createLead } from '../api'
import Reveal from '../components/Reveal'
import { useSiteContent } from '../content/ContentContext'

export default function Contact() {
  const { contact, site } = useSiteContent()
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

  const mapQuery = encodeURIComponent(site.address || 'Dandenong VIC')

  return (
    <div className="contact-page">
      <section className="contact-hero">
        <div className="page-wrap">
          <div className="contact-hero__shell">
            <div className="contact-hero__inner mc-lux-readability hero-enter">
              <p className="contact-hero__eyebrow hero-enter__item" style={{ '--hero-delay': '0ms' }}>{contact.eyebrow}</p>
              <h1 className="contact-hero__title hero-enter__item" style={{ '--hero-delay': '60ms' }}>
                {contact.title}
              </h1>
              <p className="contact-hero__lead hero-enter__item" style={{ '--hero-delay': '120ms' }}>
                {contact.lead}
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="contact-main">
        <div className="page-wrap">
          <Reveal className="contact-workspace">
            <aside className="contact-info">
              <p className="contact-info__eyebrow">{contact.infoEyebrow}</p>
              <h2 className="contact-info__title">{contact.infoTitle}</h2>

              <div className="contact-tiles">
                <div className="contact-tile">
                  <p className="contact-tile__label">Address</p>
                  <p className="contact-tile__value">{site.address}</p>
                </div>
                <div className="contact-tile">
                  <p className="contact-tile__label">Phone</p>
                  <p className="contact-tile__value">
                    <a href={site.phoneHref || `tel:${site.phone}`}>{site.phone}</a>
                  </p>
                </div>
                <div className="contact-tile">
                  <p className="contact-tile__label">Email</p>
                  <p className="contact-tile__value contact-tile__value--break">
                    <a href={`mailto:${site.email}`}>{site.email}</a>
                  </p>
                </div>
                <div className="contact-tile">
                  <p className="contact-tile__label">Hours</p>
                  <p className="contact-tile__value">
                    {site.hoursInPerson}
                    <br />
                    {site.hoursOnline}
                  </p>
                </div>
              </div>

              <div className="contact-map">
                <iframe
                  title={`${site.businessName || 'Motive Customs'} map`}
                  src={`https://www.google.com/maps?q=${mapQuery}&output=embed`}
                  loading="lazy"
                />
              </div>
            </aside>

            <div className="contact-form-panel">
              <p className="contact-form-panel__eyebrow">{contact.formEyebrow}</p>
              <h2 className="contact-form-panel__title">{contact.formTitle}</h2>

              {status === 'ok' ? (
                <p className="contact-success">
                  Thanks — your message is in. We&apos;ll reply within one business day.
                </p>
              ) : (
                <form className="contact-form" onSubmit={onSubmit}>
                  <label className="lux-form-field">
                    <span>Name *</span>
                    <input name="name" required className="lux-form-input" />
                  </label>
                  <label className="lux-form-field">
                    <span>Email *</span>
                    <input name="email" type="email" required className="lux-form-input" />
                  </label>
                  <label className="lux-form-field">
                    <span>Phone</span>
                    <input name="phone" className="lux-form-input" />
                  </label>
                  <label className="lux-form-field">
                    <span>Message *</span>
                    <textarea name="message" required rows={5} className="lux-form-input lux-form-input--area" />
                  </label>
                  {error && <p className="contact-error">{error}</p>}
                  <button
                    type="submit"
                    disabled={status === 'sending'}
                    className="mc-btn mc-btn-primary contact-form__submit"
                  >
                    {status === 'sending' ? 'Sending…' : contact.formButton}
                  </button>
                </form>
              )}
            </div>
          </Reveal>
        </div>
      </section>
    </div>
  )
}
