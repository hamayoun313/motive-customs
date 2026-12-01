import { useEffect, useState } from 'react'
import AdminPageShell from '../components/AdminPageShell'
import { adminApi } from '../api'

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
      <div className="mc-shell lux-section__shell">
        <div className="lux-filters">
          {[
            ['open', 'Open'],
            ['done', 'Handled'],
            ['all', 'All'],
          ].map(([id, label]) => (
            <button
              key={id}
              type="button"
              onClick={() => setFilter(id)}
              className={`mc-chip shrink-0 ${filter === id ? 'is-active' : ''}`}
            >
              {label}
            </button>
          ))}
        </div>
      </div>

      {error && <p className="mt-4 text-mc-danger">{error}</p>}

      <div className="admin-list">
        {leads.map((lead) => (
          <article key={lead.id} className="mc-shell admin-lead">
            <div className="admin-lead__top">
              <div>
                <div className="admin-lead__source">{lead.sourceLabel}</div>
                <h3 className="admin-lead__name">{lead.name}</h3>
                <div className="admin-lead__meta">
                  <a href={`mailto:${lead.email}`}>{lead.email}</a>
                  {lead.phone ? ` · ${lead.phone}` : ''}
                </div>
                <div className="admin-lead__meta">
                  {new Date(lead.created_at).toLocaleString('en-AU')}
                </div>
              </div>
              <div className="flex flex-wrap gap-2">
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
            {lead.payload && Object.keys(lead.payload).length > 0 && (
              <pre className="admin-lead__payload">
                {JSON.stringify(lead.payload, null, 2)}
              </pre>
            )}
          </article>
        ))}
        {leads.length === 0 && (
          <div className="mc-shell admin-panel">
            <p className="text-mc-muted">No leads in this view.</p>
          </div>
        )}
      </div>
    </AdminPageShell>
  )
}
