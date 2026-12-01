import { useMemo, useState } from 'react'
import { useSearchParams } from 'react-router-dom'
import { createLead } from '../api'
import PageShell from '../components/PageShell'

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

const MAKES = ['Toyota', 'Ford', 'Mercedes-Benz', 'BMW', 'Audi', 'Volkswagen', 'Hyundai', 'Kia', 'Mazda', 'Nissan', 'Mitsubishi', 'Isuzu', 'Holden', 'Subaru', 'Lexus', 'Tesla', 'Honda', 'Jeep', 'Land Rover', 'Other']
const STEPS = ['Your Car', 'Upgrades', 'Style', 'Details']

export default function Customise() {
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

  return (
    <PageShell
      crumb="Customise"
      eyebrow="Customise"
      title="Customise your car, any make, any model."
      lead="Pick your car, choose upgrades and tell us the look. We'll reply with an itemised AUD quote."
    >
      <section className="lux-section">
        <div className="page-wrap lux-narrow-lg">
          {status === 'ok' ? (
            <div className="mc-shell lux-section__shell">
              <p className="text-sm text-mc-muted">
                Thanks — your build request is in. We&apos;ll send an itemised AUD quote, usually within 48 hours.
              </p>
            </div>
          ) : (
            <div className="mc-shell lux-section__shell">
              <ol className="lux-steps">
                {STEPS.map((label, i) => (
                  <li
                    key={label}
                    className={`lux-step ${step === i + 1 ? 'is-active' : ''}`}
                  >
                    <span className="sm:hidden">{i + 1}</span>
                    <span className="hidden sm:inline">{i + 1}. {label}</span>
                  </li>
                ))}
              </ol>

              {step === 1 && (
                <div className="lux-form__row">
                  <label className="lux-field">
                    <span>Make *</span>
                    <select value={form.make} onChange={(e) => setForm({ ...form, make: e.target.value })} className="mc-input">
                      <option value="">Select make</option>
                      {MAKES.map((m) => <option key={m} value={m}>{m}</option>)}
                    </select>
                  </label>
                  <label className="lux-field">
                    <span>Model *</span>
                    <input value={form.model} onChange={(e) => setForm({ ...form, model: e.target.value })} className="mc-input" placeholder="e.g. Ranger Raptor" />
                  </label>
                  <label className="lux-field">
                    <span>Year</span>
                    <input value={form.year} onChange={(e) => setForm({ ...form, year: e.target.value })} className="mc-input" />
                  </label>
                  <label className="lux-field">
                    <span>Variant</span>
                    <input value={form.variant} onChange={(e) => setForm({ ...form, variant: e.target.value })} className="mc-input" />
                  </label>
                </div>
              )}

              {step === 2 && (
                <div className="lux-upgrade-grid">
                  {UPGRADES.map((u) => (
                    <button
                      key={u.key}
                      type="button"
                      onClick={() => toggle(u.key)}
                      className={`lux-upgrade ${selected.has(u.key) ? 'is-selected' : ''}`}
                    >
                      <div className="lux-upgrade__label">{u.label}</div>
                      <div className="lux-upgrade__group">{u.group}</div>
                    </button>
                  ))}
                </div>
              )}

              {step === 3 && (
                <label className="lux-field">
                  <span>Style notes</span>
                  <textarea
                    rows={5}
                    value={form.style}
                    onChange={(e) => setForm({ ...form, style: e.target.value })}
                    placeholder="Gloss black, carbon look, stealth…"
                    className="mc-input"
                  />
                </label>
              )}

              {step === 4 && (
                <div className="lux-form">
                  <label className="lux-field">
                    <span>Name *</span>
                    <input value={form.name} onChange={(e) => setForm({ ...form, name: e.target.value })} className="mc-input" />
                  </label>
                  <label className="lux-field">
                    <span>Email *</span>
                    <input type="email" value={form.email} onChange={(e) => setForm({ ...form, email: e.target.value })} className="mc-input" />
                  </label>
                  <label className="lux-field">
                    <span>Phone</span>
                    <input value={form.phone} onChange={(e) => setForm({ ...form, phone: e.target.value })} className="mc-input" />
                  </label>
                  <label className="lux-field">
                    <span>Extra notes</span>
                    <textarea rows={4} value={form.notes} onChange={(e) => setForm({ ...form, notes: e.target.value })} className="mc-input" />
                  </label>
                </div>
              )}

              {error && <p className="mt-4 text-sm text-mc-danger">{error}</p>}

              <div className="lux-wizard-nav">
                <button
                  type="button"
                  disabled={step === 1}
                  onClick={() => setStep((s) => s - 1)}
                  className="mc-btn mc-btn-ghost w-full disabled:opacity-40 sm:w-auto"
                >
                  Back
                </button>
                {step < 4 ? (
                  <button
                    type="button"
                    onClick={() => {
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
                    }}
                    className="mc-btn mc-btn-primary w-full sm:w-auto"
                  >
                    Next
                  </button>
                ) : (
                  <button
                    type="button"
                    disabled={status === 'sending' || !form.name || !form.email}
                    onClick={submit}
                    className="mc-btn mc-btn-primary w-full disabled:opacity-60 sm:w-auto"
                  >
                    {status === 'sending' ? 'Sending…' : 'Submit Build Request'}
                  </button>
                )}
              </div>
            </div>
          )}
        </div>
      </section>
    </PageShell>
  )
}
