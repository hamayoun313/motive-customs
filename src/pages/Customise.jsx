import { useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { createLead } from '../api'
import { useSiteContent } from '../content/ContentContext'

const UPGRADES = [
  { key: 'ambient', label: 'Ambient Lighting', group: 'Lighting' },
  { key: 'starlight', label: 'Starlight Door Strips', group: 'Lighting' },
  { key: 'drl', label: 'RGB DRL Headlights', group: 'Lighting' },
  { key: 'spotlights', label: 'Spotlights & Light Bars', group: 'Lighting' },
  { key: 'lip', label: 'Front Lip / Splitter', group: 'Body' },
  { key: 'spoiler', label: 'Rear Spoiler', group: 'Body' },
  { key: 'diffuser', label: 'Rear Diffuser', group: 'Body' },
  { key: 'grille', label: 'Grille Upgrade', group: 'Body' },
  { key: 'skirts', label: 'Side Skirts', group: 'Body' },
  { key: 'decals', label: 'Decals & Stripes', group: 'Finish' },
  { key: 'calipers', label: 'Caliper Painting', group: 'Finish' },
  { key: 'exhaust', label: 'Exhaust System', group: 'Finish' },
]

const MAKES = [
  'Toyota', 'Ford', 'Mercedes-Benz', 'BMW', 'Audi', 'Volkswagen', 'Hyundai', 'Kia',
  'Mazda', 'Nissan', 'Mitsubishi', 'Isuzu', 'Holden', 'Subaru', 'Lexus', 'Tesla',
  'Honda', 'Jeep', 'Land Rover', 'Other',
]
const STEPS = ['Your Car', 'Upgrades', 'Style', 'Details']

function StepCheckIcon() {
  return (
    <svg viewBox="0 0 16 16" width="14" height="14" fill="none" aria-hidden="true">
      <path
        d="M3.5 8.2 6.6 11.2 12.5 4.8"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function TileCheckIcon() {
  return (
    <svg viewBox="0 0 16 16" width="14" height="14" fill="none" aria-hidden="true">
      <path
        d="M3.5 8.2 6.6 11.2 12.5 4.8"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

export default function Customise() {
  const { customise } = useSiteContent()
  const [params] = useSearchParams()
  const preset = useMemo(
    () => new Set((params.get('upgrade') || '').split(',').map((s) => s.trim()).filter(Boolean)),
    [params],
  )
  const [step, setStep] = useState(1)
  const [selected, setSelected] = useState(() => new Set(preset))
  const [status, setStatus] = useState('idle')
  const [error, setError] = useState('')
  const [form, setForm] = useState({
    make: '', model: '', year: '', variant: '', style: '', name: '', email: '', phone: '', notes: '',
  })

  function setField(key, value) {
    setForm((prev) => ({ ...prev, [key]: value }))
  }

  function toggle(key) {
    setSelected((prev) => {
      const next = new Set(prev)
      if (next.has(key)) next.delete(key)
      else next.add(key)
      return next
    })
  }

  async function submit() {
    setStatus('sending')
    setError('')
    const upgrades = UPGRADES.filter((u) => selected.has(u.key)).map((u) => u.label)
    try {
      await createLead({
        source: 'customise',
        name: form.name,
        email: form.email,
        phone: form.phone,
        message: form.notes,
        payload: {
          make: form.make,
          model: form.model,
          year: form.year,
          variant: form.variant,
          style: form.style,
          upgrades,
        },
      })
      setStatus('ok')
    } catch (err) {
      setStatus('idle')
      setError(err.message || 'Could not send build request.')
    }
  }

  function goNext() {
    if (step === 1 && (!form.make || !form.model)) {
      setError('Make and model are required.')
      return
    }
    if (step === 2 && selected.size === 0) {
      setError('Pick at least one upgrade.')
      return
    }
    setError('')
    setStep((s) => s + 1)
  }

  return (
    <div className="customise-page">
      <section className="customise-hero">
        <div className="page-wrap">
          <div className="customise-hero__shell">
            <div className="customise-hero__inner mc-lux-readability hero-enter">
              <p className="customise-hero__eyebrow hero-enter__item" style={{ '--hero-delay': '0ms' }}>{customise.eyebrow}</p>
              <h1 className="customise-hero__title hero-enter__item" style={{ '--hero-delay': '60ms' }}>
                {customise.title}
              </h1>
              <p className="customise-hero__lead hero-enter__item" style={{ '--hero-delay': '120ms' }}>
                {customise.lead}
              </p>
            </div>
          </div>
        </div>
      </section>

      <section className="customise-workspace-section">
        <div className="page-wrap customise-workspace-wrap">
          {status === 'ok' ? (
            <div className="customise-workspace">
              <div className="customise-workspace__inner">
                <p className="customise-success">
                  Thanks — your build request is in. We&apos;ll send an itemised AUD quote, usually within 48 hours.
                </p>
              </div>
            </div>
          ) : (
            <div className="customise-workspace">
              <ol className="customise-steps" aria-label="Customisation steps">
                {STEPS.map((label, i) => {
                  const index = i + 1
                  const isActive = step === index
                  const isDone = step > index
                  const stateClass = isActive ? ' is-active' : isDone ? ' is-done' : ' is-upcoming'
                  return (
                    <li key={label} className={`customise-step${stateClass}`}>
                      <span className="customise-step__num" aria-hidden="true">
                        {isDone ? <StepCheckIcon /> : index}
                      </span>
                      <span className="customise-step__label">{label}</span>
                    </li>
                  )
                })}
              </ol>

              <div className="customise-workspace__inner">
                {step === 1 && (
                  <div key="step-1" className="customise-panel customise-panel--enter">
                    <h2 className="customise-panel__title">Your Car</h2>
                    <div className="customise-fields customise-fields--car">
                      <label className="customise-field">
                        <span>Make *</span>
                        <select
                          value={form.make}
                          onChange={(e) => setField('make', e.target.value)}
                          className="customise-input"
                        >
                          <option value="">Select make</option>
                          {MAKES.map((m) => (
                            <option key={m} value={m}>{m}</option>
                          ))}
                        </select>
                      </label>
                      <label className="customise-field">
                        <span>Model *</span>
                        <input
                          value={form.model}
                          onChange={(e) => setField('model', e.target.value)}
                          className="customise-input"
                          placeholder="e.g. Ranger Raptor"
                        />
                      </label>
                      <label className="customise-field">
                        <span>Year</span>
                        <input
                          value={form.year}
                          onChange={(e) => setField('year', e.target.value)}
                          className="customise-input"
                        />
                      </label>
                      <label className="customise-field">
                        <span>Variant</span>
                        <input
                          value={form.variant}
                          onChange={(e) => setField('variant', e.target.value)}
                          className="customise-input"
                        />
                      </label>
                    </div>
                  </div>
                )}

                {step === 2 && (
                  <div key="step-2" className="customise-panel customise-panel--enter">
                    <h2 className="customise-panel__title">Upgrades</h2>
                    <div className="customise-tiles">
                      {UPGRADES.map((u) => {
                        const on = selected.has(u.key)
                        return (
                          <button
                            key={u.key}
                            type="button"
                            onClick={() => toggle(u.key)}
                            aria-pressed={on}
                            className={`customise-tile${on ? ' is-selected' : ''}`}
                          >
                            <span className="customise-tile__check" aria-hidden="true">
                              {on ? <TileCheckIcon /> : null}
                            </span>
                            <span className="customise-tile__label">{u.label}</span>
                            <span className="customise-tile__group">{u.group}</span>
                          </button>
                        )
                      })}
                    </div>
                  </div>
                )}

                {step === 3 && (
                  <div key="step-3" className="customise-panel customise-panel--enter">
                    <h2 className="customise-panel__title">Style</h2>
                    <label className="customise-field customise-field--spaced">
                      <span>Style notes</span>
                      <textarea
                        rows={6}
                        value={form.style}
                        onChange={(e) => setField('style', e.target.value)}
                        placeholder="Gloss black, carbon look, stealth…"
                        className="customise-input customise-input--area"
                      />
                    </label>
                  </div>
                )}

                {step === 4 && (
                  <div key="step-4" className="customise-panel customise-panel--enter">
                    <h2 className="customise-panel__title">Details</h2>
                    <div className="customise-fields customise-fields--details">
                      <label className="customise-field">
                        <span>Name *</span>
                        <input
                          value={form.name}
                          onChange={(e) => setField('name', e.target.value)}
                          className="customise-input"
                        />
                      </label>
                      <label className="customise-field">
                        <span>Email *</span>
                        <input
                          type="email"
                          value={form.email}
                          onChange={(e) => setField('email', e.target.value)}
                          className="customise-input"
                        />
                      </label>
                      <label className="customise-field">
                        <span>Phone</span>
                        <input
                          value={form.phone}
                          onChange={(e) => setField('phone', e.target.value)}
                          className="customise-input"
                        />
                      </label>
                      <label className="customise-field customise-field--full">
                        <span>Extra notes</span>
                        <textarea
                          rows={4}
                          value={form.notes}
                          onChange={(e) => setField('notes', e.target.value)}
                          className="customise-input customise-input--area"
                        />
                      </label>
                    </div>
                  </div>
                )}

                {error && <p className="customise-error">{error}</p>}

                <div className="customise-nav">
                  <button
                    type="button"
                    disabled={step === 1}
                    onClick={() => setStep((s) => s - 1)}
                    className="mc-btn mc-btn-ghost customise-nav__btn"
                  >
                    Back
                  </button>
                  {step < 4 ? (
                    <button
                      type="button"
                      onClick={goNext}
                      className="mc-btn mc-btn-primary customise-nav__btn"
                    >
                      Next
                    </button>
                  ) : (
                    <button
                      type="button"
                      disabled={status === 'sending' || !form.name || !form.email}
                      onClick={submit}
                      className="mc-btn mc-btn-primary customise-nav__btn"
                    >
                      {status === 'sending' ? 'Sending…' : 'Submit Build Request'}
                    </button>
                  )}
                </div>
              </div>
            </div>
          )}
        </div>
      </section>
    </div>
  )
}
