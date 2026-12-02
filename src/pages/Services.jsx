import { Link } from 'react-router-dom'
import Reveal from '../components/Reveal'
import { useSiteContent } from '../content/ContentContext'

export default function Services() {
  const { services } = useSiteContent()
  const items = services.items || []

  return (
    <div className="services-page">
      <section className="services-hero">
        <div className="page-wrap">
          <div className="services-hero__shell">
            <div className="services-hero__inner mc-lux-readability hero-enter">
              <p className="services-hero__eyebrow hero-enter__item" style={{ '--hero-delay': '0ms' }}>{services.eyebrow}</p>
              <h1 className="services-hero__title hero-enter__item" style={{ '--hero-delay': '60ms' }}>
                {services.title}
              </h1>
              <p className="services-hero__lead hero-enter__item" style={{ '--hero-delay': '120ms' }}>
                {services.lead}
              </p>
              <div className="services-hero__actions hero-enter__item" style={{ '--hero-delay': '180ms' }}>
                <Link to="/quote" className="mc-btn mc-btn-primary">{services.primaryCta}</Link>
                <Link to="/customise" className="mc-btn mc-btn-ghost">{services.secondaryCta}</Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="services-list">
        <div className="page-wrap services-list__stack">
          {items.map((s, i) => (
            <Reveal
              key={s.id}
              as="article"
              id={s.id}
              className={`services-item ${i % 2 ? 'is-reversed' : ''} ${i % 2 ? 'is-metal-alt' : ''}`}
            >
              <div className={`services-item__media${s.imageFit === 'contain' ? ' is-contain' : ''}`}>
                <img
                  src={s.image}
                  alt=""
                  className={s.imageFit === 'contain' ? 'is-contain' : 'is-cover'}
                  loading="lazy"
                  decoding="async"
                  width="960"
                  height="720"
                />
              </div>
              <div className="services-item__copy mc-lux-readability">
                <p className="services-item__num">{String(i + 1).padStart(2, '0')}</p>
                <h2 className="services-item__title">{s.title}</h2>
                <p className="services-item__text">{s.text}</p>
                <Link to={`/quote?service=${s.id}`} className="mc-btn mc-btn-primary">
                  Request This Service
                </Link>
              </div>
            </Reveal>
          ))}
        </div>
      </section>

      <section className="services-cta">
        <div className="page-wrap">
          <Reveal className="services-cta__shell">
            <div className="services-cta__inner mc-lux-readability">
              <p className="services-cta__eyebrow">{services.ctaEyebrow}</p>
              <h2 className="services-cta__title">{services.ctaTitle}</h2>
              <p className="services-cta__lead">{services.ctaLead}</p>
              <Link to="/quote" className="mc-btn mc-btn-primary mc-btn-cta">
                {services.ctaButton}
              </Link>
            </div>
          </Reveal>
        </div>
      </section>
    </div>
  )
}
