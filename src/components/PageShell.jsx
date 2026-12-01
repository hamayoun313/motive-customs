import { Link } from 'react-router-dom'

export default function PageShell({
  crumb,
  eyebrow,
  title,
  lead,
  actions,
  children,
  className = '',
  shellClassName = '',
}) {
  return (
    <div className={`lux-page ${className}`}>
      <section className="lux-hero">
        <div className="page-wrap">
          <div className={`mc-shell lux-hero__shell ${shellClassName}`}>
            {crumb && (
              <div className="lux-hero__crumb">
                <Link to="/">Home</Link>
                <span>/</span>
                <span>{crumb}</span>
              </div>
            )}
            {eyebrow && <p className="eyebrow">{eyebrow}</p>}
            <h1 className="lux-hero__title">{title}</h1>
            {lead && <p className="lux-hero__lead">{lead}</p>}
            {actions && <div className="lux-hero__actions">{actions}</div>}
          </div>
        </div>
      </section>
      {children}
    </div>
  )
}
