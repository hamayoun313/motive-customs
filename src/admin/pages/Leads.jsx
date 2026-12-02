import { useEffect, useState } from 'react'
import AdminPageShell from '../components/AdminPageShell'
import { adminApi } from '../api'

const LABEL_MAP = {
  service: 'Service',
  upgrade: 'Upgrade',
  upgrades: 'Selected upgrades',
  make: 'Vehicle make',
  model: 'Model',
  year: 'Year',
  variant: 'Variant',
  style: 'Style notes',
  styleNotes: 'Style notes',
  style_notes: 'Style notes',
  notes: 'Additional notes',
  additionalNotes: 'Additional notes',
  additional_notes: 'Additional notes',
  message: 'Message',
  phone: 'Phone',
  email: 'Email',
  name: 'Name',
  budget: 'Budget',
  vehicle: 'Vehicle',
  car: 'Vehicle',
  colour: 'Colour',
  color: 'Colour',
  finish: 'Finish',
}

function humanLabel(key) {
  if (LABEL_MAP[key]) return LABEL_MAP[key]
  return String(key)
    .replace(/[_-]+/g, ' ')
    .replace(/([a-z])([A-Z])/g, '$1 $2')
    .replace(/\b\w/g, (c) => c.toUpperCase())
}

function formatValue(value) {
  if (value == null || value === '') return null
  if (typeof value === 'boolean') return value ? 'Yes' : 'No'
  if (typeof value === 'number') return String(value)
  if (typeof value === 'string') {
    if (/^[a-z0-9_-]+$/i.test(value) && value.includes('-') === false && value === value.toLowerCase()) {
      return value.replace(/[_-]+/g, ' ').replace(/\b\w/g, (c) => c.toUpperCase())
    }
    return value
  }
  if (Array.isArray(value)) {
    const parts = value.map(formatValue).filter(Boolean)
    return parts.length ? parts.join(', ') : null
  }
  if (typeof value === 'object') {
    return null
  }
  try {
    return String(value)
  } catch {
    return null
  }
}

function flattenPayload(payload, prefix = '') {
  if (!payload || typeof payload !== 'object' || Array.isArray(payload)) return []
  const rows = []
  for (const [key, value] of Object.entries(payload)) {
    if (value == null || value === '') continue
    const label = prefix ? `${prefix} · ${humanLabel(key)}` : humanLabel(key)
    if (Array.isArray(value)) {
      const formatted = formatValue(value)
      if (formatted) rows.push({ label, value: formatted })
      continue
    }
    if (typeof value === 'object') {
      rows.push(...flattenPayload(value, label))
      continue
    }
    const formatted = formatValue(value)
    if (formatted) rows.push({ label, value: formatted })
  }
  return rows
}

export default function AdminLeads() {
  const [leads, setLeads] = useState([])
  const [filter, setFilter] = useState('open')
  const [error, setError] = useState('')

  async function load() {
    setError('')
    try {
      const params = {}
      if (filter === 'open') params.handled = 'false'
      if (filter === 'done') params.handled = 'true'
      setLeads(await adminApi.leads(params))
    } catch (e) {
      setError(e.message)
    }
  }

  useEffect(() => { load() }, [filter])

  async function markHandled(lead, handled) {
    await adminApi.updateLead(lead.id, { handled })
    load()
  }

  async function remove(lead) {
    if (!confirm(`Delete lead from ${lead.name}?`)) return
    await adminApi.deleteLead(lead.id)
    load()
  }

  return (
    <AdminPageShell
      eyebrow="Inbox"
      title="Leads"
      lead="Contact, quote and customise requests from the website."
    >
      <div className="admin-toolbar-panel">
        <div className="admin-filter-chips">
          {[
            ['open', 'Open'],
            ['done', 'Handled'],
            ['all', 'All'],
          ].map(([id, label]) => (
            <button
              key={id}
              type="button"
              onClick={() => setFilter(id)}
              className={`admin-chip ${filter === id ? 'is-active' : ''}`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {error && <p className="admin-inline-error">{error}</p>}

      <div className="admin-leads">
        {leads.map((lead) => {
          const details = flattenPayload(lead.payload)
          return (
            <article key={lead.id} className="admin-lead">
              <div className="admin-lead__top">
                <div>
                  <div className="admin-lead__source-row">
                    <span className="admin-lead__source">{lead.sourceLabel || 'Lead'}</span>
                    <span className={`admin-status ${lead.handled ? 'is-success' : 'is-warning'}`}>
                      {lead.handled ? 'Handled' : 'Open'}
                    </span>
                  </div>
                  <h3 className="admin-lead__name">{lead.name || 'Unknown'}</h3>
                  <div className="admin-lead__meta">
                    {lead.email ? <a href={`mailto:${lead.email}`}>{lead.email}</a> : null}
                    {lead.phone ? <span>{lead.email ? ' · ' : ''}{lead.phone}</span> : null}
                  </div>
                  <div className="admin-lead__time">
                    {lead.created_at ? new Date(lead.created_at).toLocaleString('en-AU') : ''}
                  </div>
                </div>
                <div className="admin-lead__actions">
                  <button
                    type="button"
                    onClick={() => markHandled(lead, !lead.handled)}
                    className="admin-mini-btn"
                  >
                    {lead.handled ? 'Reopen' : 'Mark handled'}
                  </button>
                  <button
                    type="button"
                    onClick={() => remove(lead)}
                    className="admin-mini-btn is-danger"
                  >
                    Delete
                  </button>
                </div>
              </div>
              {lead.message && (
                <p className="admin-lead__message">{lead.message}</p>
              )}
              {details.length > 0 && (
                <dl className="admin-lead__details">
                  {details.map((row) => (
                    <div key={`${lead.id}-${row.label}`} className="admin-lead__detail">
                      <dt>{row.label}</dt>
                      <dd>{row.value}</dd>
                    </div>
                  ))}
                </dl>
              )}
            </article>
          )
        })}
        {leads.length === 0 && (
          <div className="admin-panel admin-state">
            <p>No leads in this view.</p>
          </div>
        )}
      </div>
    </AdminPageShell>
  )
}
