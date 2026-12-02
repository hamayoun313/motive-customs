export default function AdminPageShell({
  eyebrow,
  title,
  lead,
  actions,
  children,
  className = '',
}) {
  return (
    <div className={`admin-page ${className}`}>
      <section className="admin-hero">
        <div className="admin-hero__row">
          <div className="admin-hero__copy">
            {eyebrow && <p className="admin-hero__eyebrow">{eyebrow}</p>}
            <h1 className="admin-page__title">{title}</h1>
            {lead && <p className="admin-page__lead">{lead}</p>}
          </div>
          {actions && <div className="admin-hero__actions">{actions}</div>}
        </div>
      </section>
      <div className="admin-page__body">{children}</div>
    </div>
  )
}
