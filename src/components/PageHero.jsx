import { Link } from 'react-router-dom'

export default function PageHero({ crumb, title, lead, eyebrow }) {
  return (
    <section className="page-hero">
      <div className="page-wrap page-hero-inner">
        {crumb && (
          <div className="mb-3 text-xs text-mc-muted sm:text-sm">
            <Link to="/" className="hover:text-mc-ink">Home</Link>
            <span className="mx-2">/</span>
            <span>{crumb}</span>
          </div>
        )}
        {eyebrow && <p className="eyebrow mb-3">{eyebrow}</p>}
        <h1 className="page-title text-mc-ink">{title}</h1>
        {lead && (
          <p className="mt-3 max-w-2xl text-sm leading-relaxed text-mc-muted sm:mt-4 sm:text-base">
            {lead}
          </p>
        )}
      </div>
    </section>
  )
}
