import { Link } from 'react-router-dom'
import Reveal from '../components/Reveal'

const services = [
  {
    id: 'lighting',
    title: 'Lighting Upgrades',
    text: 'LED headlight upgrades and interior ambient lighting for any make and model — wired and finished to look factory.',
    image: '/images/stock/led-showroom.jpg',
    imageFit: 'cover',
  },
  {
    id: 'body-kits',
    title: 'Body Kits & Styling',
    text: 'Spoilers, diffusers, front lips and grilles sourced and fitted with panel gaps checked at every stage.',
    image: '/images/stock/widebody.jpg',
    imageFit: 'cover',
  },
  {
    id: 'wraps',
    title: 'Decals & Graphics',
    text: 'Cut-vinyl stripe kits and cargo graphics designed around your vehicle’s panel lines, installed in-house.',
    image: '/images/stock/decal-cutting.jpg',
    imageFit: 'cover',
  },
  {
    id: 'calipers',
    title: 'Brake Caliper Painting',
    text: 'Calipers removed, cleaned and painted in a heat-resistant finish — any colour to match your build.',
    image: '/images/stock/caliper-amg-real.jpg',
    imageFit: 'cover',
  },
  {
    id: 'exhaust',
    title: 'Exhaust Systems',
    text: 'Cat-back and full systems supplied and installed for Ranger Raptor, Hilux and more.',
    image: '/images/stock/exhaust-raptor.jpg',
    imageFit: 'contain',
  },
]

export default function Services() {
  return (
    <div className="services-page">
      <section className="services-hero">
        <div className="page-wrap">
          <div className="services-hero__shell">
            <div className="services-hero__inner mc-lux-readability hero-enter">
              <p className="services-hero__eyebrow hero-enter__item" style={{ '--hero-delay': '0ms' }}>Services</p>
              <h1 className="services-hero__title hero-enter__item" style={{ '--hero-delay': '60ms' }}>
                Every build starts with a service plan, not a guess.
              </h1>
              <p className="services-hero__lead hero-enter__item" style={{ '--hero-delay': '120ms' }}>
                Five core services, supplied and installed in-house, from first consult to final detail.
              </p>
              <div className="services-hero__actions hero-enter__item" style={{ '--hero-delay': '180ms' }}>
                <Link to="/quote" className="mc-btn mc-btn-primary">Get A Quote</Link>
                <Link to="/customise" className="mc-btn mc-btn-ghost">Custom Builds</Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="services-list">
        <div className="page-wrap services-list__stack">
          {services.map((s, i) => (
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
              <p className="services-cta__eyebrow">Start Your Build</p>
              <h2 className="services-cta__title">
                Tell us the car. We&apos;ll shape the service plan.
              </h2>
              <p className="services-cta__lead">
                Send a quote with the service you need — we usually reply within 48 hours with an itemised AUD plan.
              </p>
              <Link to="/quote" className="mc-btn mc-btn-primary mc-btn-cta">
                Get A Quote
              </Link>
            </div>
          </Reveal>
        </div>
      </section>
    </div>
  )
}
