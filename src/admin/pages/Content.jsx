import { useEffect, useState } from 'react'
import AdminPageShell from '../components/AdminPageShell'
import { adminApi } from '../api'
import { DEFAULT_PAGES, mergePages } from '../../content/defaults'

const TABS = [
  { id: 'site', label: 'Business / Footer' },
  { id: 'home', label: 'Homepage' },
  { id: 'services', label: 'Services' },
  { id: 'about', label: 'About' },
  { id: 'contact', label: 'Contact' },
  { id: 'shop', label: 'Shop' },
  { id: 'quote', label: 'Quote' },
  { id: 'customise', label: 'Customise' },
]

function Field({ label, value, onChange, multiline, rows = 3 }) {
  return (
    <label className="lux-form-field">
      <span>{label}</span>
      {multiline ? (
        <textarea
          className="lux-form-input lux-form-input--area"
          rows={rows}
          value={value ?? ''}
          onChange={(e) => onChange(e.target.value)}
        />
      ) : (
        <input
          className="lux-form-input"
          value={value ?? ''}
          onChange={(e) => onChange(e.target.value)}
        />
      )}
    </label>
  )
}

function setPath(obj, path, value) {
  const next = structuredClone(obj)
  const keys = path.split('.')
  let cur = next
  for (let i = 0; i < keys.length - 1; i += 1) {
    const k = keys[i]
    const idx = Number.isInteger(Number(k)) && k === String(Number(k)) ? Number(k) : k
    if (cur[idx] == null) cur[idx] = {}
    cur = cur[idx]
  }
  const last = keys[keys.length - 1]
  const lastKey = Number.isInteger(Number(last)) && last === String(Number(last)) ? Number(last) : last
  cur[lastKey] = value
  return next
}

export default function AdminContent() {
  const [tab, setTab] = useState('site')
  const [pages, setPages] = useState(DEFAULT_PAGES)
  const [msg, setMsg] = useState('')
  const [error, setError] = useState('')
  const [saving, setSaving] = useState(false)

  useEffect(() => {
    adminApi.content()
      .then((data) => setPages(mergePages(data.pages)))
      .catch((e) => setError(e.message))
  }, [])

  function patch(path, value) {
    setPages((prev) => setPath(prev, path, value))
  }

  async function onSave(e) {
    e.preventDefault()
    setSaving(true)
    setMsg('')
    setError('')
    try {
      const saved = await adminApi.updateContent(pages)
      setPages(mergePages(saved.pages))
      setMsg('Site content saved. Refresh the public site to see changes.')
    } catch (err) {
      setError(err.message)
    } finally {
      setSaving(false)
    }
  }

  function resetSection() {
    setPages((prev) => ({
      ...prev,
      [tab]: structuredClone(DEFAULT_PAGES[tab]),
    }))
  }

  const section = pages[tab] || {}

  return (
    <AdminPageShell
      eyebrow="Website"
      title="Site Content"
      lead="Edit homepage cards, heroes, footer contact details and page copy without touching code."
    >
      <div className="admin-content-tabs" role="tablist" aria-label="Content sections">
        {TABS.map((t) => (
          <button
            key={t.id}
            type="button"
            role="tab"
            aria-selected={tab === t.id}
            className={`admin-content-tabs__chip${tab === t.id ? ' is-active' : ''}`}
            onClick={() => setTab(t.id)}
          >
            {t.label}
          </button>
        ))}
      </div>

      <form onSubmit={onSave} className="admin-form-panel admin-content-form">
        {tab === 'site' && (
          <>
            <Field label="Business name" value={section.businessName} onChange={(v) => patch('site.businessName', v)} />
            <Field label="Footer blurb" value={section.footerBlurb} onChange={(v) => patch('site.footerBlurb', v)} multiline />
            <Field label="Address" value={section.address} onChange={(v) => patch('site.address', v)} />
            <Field label="Phone (display)" value={section.phone} onChange={(v) => patch('site.phone', v)} />
            <Field label="Phone link (tel:…)" value={section.phoneHref} onChange={(v) => patch('site.phoneHref', v)} />
            <Field label="Email" value={section.email} onChange={(v) => patch('site.email', v)} />
            <Field label="Hours (in person)" value={section.hoursInPerson} onChange={(v) => patch('site.hoursInPerson', v)} />
            <Field label="Hours (online)" value={section.hoursOnline} onChange={(v) => patch('site.hoursOnline', v)} />
            <Field
              label="Footer service labels (one per line)"
              value={(section.serviceLabels || []).join('\n')}
              onChange={(v) => patch('site.serviceLabels', v.split('\n').map((s) => s.trim()).filter(Boolean))}
              multiline
            />
          </>
        )}

        {tab === 'home' && (
          <>
            <h3 className="admin-content-form__heading">Hero</h3>
            <Field label="Eyebrow" value={section.heroEyebrow} onChange={(v) => patch('home.heroEyebrow', v)} />
            <Field label="Title before italic" value={section.heroTitleBefore} onChange={(v) => patch('home.heroTitleBefore', v)} />
            <Field label="Title italic word" value={section.heroTitleEm} onChange={(v) => patch('home.heroTitleEm', v)} />
            <Field label="Title after italic" value={section.heroTitleAfter} onChange={(v) => patch('home.heroTitleAfter', v)} />
            <Field label="Lead" value={section.heroLead} onChange={(v) => patch('home.heroLead', v)} multiline />
            <Field label="Primary CTA" value={section.heroPrimaryCta} onChange={(v) => patch('home.heroPrimaryCta', v)} />
            <Field label="Secondary CTA" value={section.heroSecondaryCta} onChange={(v) => patch('home.heroSecondaryCta', v)} />
            <Field label="Hero image path" value={section.heroImage} onChange={(v) => patch('home.heroImage', v)} />
            <Field label="Hero image alt" value={section.heroImageAlt} onChange={(v) => patch('home.heroImageAlt', v)} />

            <h3 className="admin-content-form__heading">Stats cards</h3>
            {(section.proof || []).map((item, i) => (
              <div key={item.id || i} className="admin-content-form__row2">
                <Field label={`Stat ${i + 1} value`} value={item.num} onChange={(v) => patch(`home.proof.${i}.num`, v)} />
                <Field label={`Stat ${i + 1} label`} value={item.label} onChange={(v) => patch(`home.proof.${i}.label`, v)} />
              </div>
            ))}

            <h3 className="admin-content-form__heading">Service lanes (3 cards)</h3>
            <Field label="Section eyebrow" value={section.lanesEyebrow} onChange={(v) => patch('home.lanesEyebrow', v)} />
            <Field label="Section title" value={section.lanesTitle} onChange={(v) => patch('home.lanesTitle', v)} />
            <Field label="Section link label" value={section.lanesLink} onChange={(v) => patch('home.lanesLink', v)} />
            {(section.pillars || []).map((item, i) => (
              <div key={i} className="admin-content-card">
                <Field label={`Card ${i + 1} title`} value={item.title} onChange={(v) => patch(`home.pillars.${i}.title`, v)} />
                <Field label="Text" value={item.text} onChange={(v) => patch(`home.pillars.${i}.text`, v)} multiline />
                <Field label="Image path" value={item.image} onChange={(v) => patch(`home.pillars.${i}.image`, v)} />
              </div>
            ))}

            <h3 className="admin-content-form__heading">Featured catalogue</h3>
            <Field label="Featured eyebrow" value={section.featuredEyebrow} onChange={(v) => patch('home.featuredEyebrow', v)} />
            <Field label="Featured title" value={section.featuredTitle} onChange={(v) => patch('home.featuredTitle', v)} />
            <Field label="Featured link label" value={section.featuredLink} onChange={(v) => patch('home.featuredLink', v)} />

            <h3 className="admin-content-form__heading">Workshop + CTA</h3>
            <Field label="Workshop eyebrow" value={section.workshopEyebrow} onChange={(v) => patch('home.workshopEyebrow', v)} />
            <Field label="Workshop title" value={section.workshopTitle} onChange={(v) => patch('home.workshopTitle', v)} />
            <Field label="Workshop lead" value={section.workshopLead} onChange={(v) => patch('home.workshopLead', v)} multiline />
            <Field label="Workshop image" value={section.workshopImage} onChange={(v) => patch('home.workshopImage', v)} />
            <Field
              label="Workshop checklist (one per line)"
              value={(section.workshopChecks || []).join('\n')}
              onChange={(v) => patch('home.workshopChecks', v.split('\n').map((s) => s.trim()).filter(Boolean))}
              multiline
            />
            <Field label="Workshop primary CTA" value={section.workshopPrimaryCta} onChange={(v) => patch('home.workshopPrimaryCta', v)} />
            <Field label="Workshop secondary CTA" value={section.workshopSecondaryCta} onChange={(v) => patch('home.workshopSecondaryCta', v)} />
            <Field label="CTA eyebrow" value={section.ctaEyebrow} onChange={(v) => patch('home.ctaEyebrow', v)} />
            <Field label="CTA title" value={section.ctaTitle} onChange={(v) => patch('home.ctaTitle', v)} />
            <Field label="CTA lead" value={section.ctaLead} onChange={(v) => patch('home.ctaLead', v)} multiline />
            <Field label="CTA button" value={section.ctaButton} onChange={(v) => patch('home.ctaButton', v)} />
            <Field
              label="Marquee labels (one per line)"
              value={(section.marquee || []).join('\n')}
              onChange={(v) => patch('home.marquee', v.split('\n').map((s) => s.trim()).filter(Boolean))}
              multiline
            />
          </>
        )}

        {tab === 'services' && (
          <>
            <Field label="Eyebrow" value={section.eyebrow} onChange={(v) => patch('services.eyebrow', v)} />
            <Field label="Title" value={section.title} onChange={(v) => patch('services.title', v)} />
            <Field label="Lead" value={section.lead} onChange={(v) => patch('services.lead', v)} multiline />
            <Field label="Primary CTA" value={section.primaryCta} onChange={(v) => patch('services.primaryCta', v)} />
            <Field label="Secondary CTA" value={section.secondaryCta} onChange={(v) => patch('services.secondaryCta', v)} />
            {(section.items || []).map((item, i) => (
              <div key={item.id || i} className="admin-content-card">
                <Field label={`Service ${i + 1} title`} value={item.title} onChange={(v) => patch(`services.items.${i}.title`, v)} />
                <Field label="Text" value={item.text} onChange={(v) => patch(`services.items.${i}.text`, v)} multiline />
                <Field label="Image path" value={item.image} onChange={(v) => patch(`services.items.${i}.image`, v)} />
              </div>
            ))}
            <Field label="Bottom CTA eyebrow" value={section.ctaEyebrow} onChange={(v) => patch('services.ctaEyebrow', v)} />
            <Field label="Bottom CTA title" value={section.ctaTitle} onChange={(v) => patch('services.ctaTitle', v)} />
            <Field label="Bottom CTA lead" value={section.ctaLead} onChange={(v) => patch('services.ctaLead', v)} multiline />
            <Field label="Bottom CTA button" value={section.ctaButton} onChange={(v) => patch('services.ctaButton', v)} />
          </>
        )}

        {tab === 'about' && (
          <>
            <Field label="Eyebrow" value={section.eyebrow} onChange={(v) => patch('about.eyebrow', v)} />
            <Field label="Hero title" value={section.title} onChange={(v) => patch('about.title', v)} />
            <Field label="Hero lead" value={section.lead} onChange={(v) => patch('about.lead', v)} multiline />
            <Field label="Primary CTA" value={section.primaryCta} onChange={(v) => patch('about.primaryCta', v)} />
            <Field label="Secondary CTA" value={section.secondaryCta} onChange={(v) => patch('about.secondaryCta', v)} />
            <Field label="Story eyebrow" value={section.storyEyebrow} onChange={(v) => patch('about.storyEyebrow', v)} />
            <Field label="Story title" value={section.storyTitle} onChange={(v) => patch('about.storyTitle', v)} />
            <Field label="Story text" value={section.storyText} onChange={(v) => patch('about.storyText', v)} multiline rows={5} />
            <Field label="Story image" value={section.storyImage} onChange={(v) => patch('about.storyImage', v)} />
            <Field label="Story CTA" value={section.storyCta} onChange={(v) => patch('about.storyCta', v)} />
          </>
        )}

        {tab === 'contact' && (
          <>
            <Field label="Eyebrow" value={section.eyebrow} onChange={(v) => patch('contact.eyebrow', v)} />
            <Field label="Title" value={section.title} onChange={(v) => patch('contact.title', v)} />
            <Field label="Lead" value={section.lead} onChange={(v) => patch('contact.lead', v)} multiline />
            <Field label="Info eyebrow" value={section.infoEyebrow} onChange={(v) => patch('contact.infoEyebrow', v)} />
            <Field label="Info title" value={section.infoTitle} onChange={(v) => patch('contact.infoTitle', v)} />
            <Field label="Form eyebrow" value={section.formEyebrow} onChange={(v) => patch('contact.formEyebrow', v)} />
            <Field label="Form title" value={section.formTitle} onChange={(v) => patch('contact.formTitle', v)} />
            <Field label="Form button" value={section.formButton} onChange={(v) => patch('contact.formButton', v)} />
            <p className="admin-content-form__hint">Address, phone, email and hours are edited in the Business / Footer tab.</p>
          </>
        )}

        {(tab === 'shop' || tab === 'quote' || tab === 'customise') && (
          <>
            <Field label="Eyebrow" value={section.eyebrow} onChange={(v) => patch(`${tab}.eyebrow`, v)} />
            <Field label="Title" value={section.title} onChange={(v) => patch(`${tab}.title`, v)} />
            <Field label="Lead" value={section.lead} onChange={(v) => patch(`${tab}.lead`, v)} multiline />
            {tab === 'quote' && (
              <Field label="Submit button" value={section.button} onChange={(v) => patch('quote.button', v)} />
            )}
          </>
        )}

        {msg && <p className="admin-form-panel__msg">{msg}</p>}
        {error && <p className="admin-form-panel__error">{error}</p>}

        <div className="admin-content-form__actions">
          <button type="submit" className="mc-btn mc-btn-primary" disabled={saving}>
            {saving ? 'Saving…' : 'Save content'}
          </button>
          <button type="button" className="mc-btn mc-btn-ghost" onClick={resetSection}>
            Reset this tab to defaults
          </button>
        </div>
      </form>
    </AdminPageShell>
  )
}
