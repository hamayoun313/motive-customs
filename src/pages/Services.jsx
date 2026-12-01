import { Link } from 'react-router-dom'
import Reveal from '../components/Reveal'

const services = [
  {
    id: 'lighting',
    title: 'Lighting Upgrades',
    text: 'LED headlight upgrades and interior ambient lighting for any make and model — wired and finished to look factory.',
    image: '/images/stock/led-showroom.jpg',
  },
  {
    id: 'body-kits',
    title: 'Body Kits & Styling',
    text: 'Spoilers, diffusers, front lips and grilles sourced and fitted with panel gaps checked at every stage.',
    image: '/images/stock/widebody.jpg',
  },
  {
    id: 'wraps',
    title: 'Decals & Graphics',
    text: 'Cut-vinyl stripe kits and cargo graphics designed around your vehicle’s panel lines, installed in-house.',
    image: '/images/stock/decal-cutting.jpg',
  },
  {
    id: 'calipers',
    title: 'Brake Caliper Painting',
    text: 'Calipers removed, cleaned and painted in a heat-resistant finish — any colour to match your build.',
    image: '/images/stock/caliper-paint.jpg',
  },
  {
    id: 'exhaust',
    title: 'Exhaust Systems',
    text: 'Cat-back and full systems supplied and installed for Ranger Raptor, Hilux and more.',
    image: '/images/stock/exhaust-raptor.jpg',
  },
]

export default function Services() {
  return (
    <div className="services-page">
      <section className="services-hero">
        <div className="page-wrap">
          <div className="mc-shell services-hero__shell">
            <div className="services-hero__crumb">
              <Link to="/">Home</Link>
              <span>/</span>
              <span>Services</span>
            </div>
            <p className="eyebrow">Services</p>
            <h1 className="services-hero__title">
              Every build starts with a service plan, not a guess.
            </h1>
            <p className="services-hero__lead">
              Five core services, supplied and installed in-house, from first consult to final detail.
            </p>
            <div className="services-hero__actions">
              <Link to="/quote" className="mc-btn mc-btn-primary">Get A Quote</Link>
              <Link to="/customise" className="mc-btn mc-btn-ghost">Custom Builds</Link>
            </div>
          </div>
        </div>
      </section>

      <section className="services-list">
        <div className="page-wrap services-list__stack">
          {services.map((s, i) => (
            <Reveal key={s.id} as="article" id={s.id} className={`mc-shell services-item ${i % 2 ? 'is-reversed' : ''}`}>
              <div className="services-item__media mc-media">
                <img src={s.image} alt="" />
              </div>
              <div className="services-item__copy mc-inset-panel">
                <p className="eyebrow">{String(i + 1).padStart(2, '0')}</p>
                <h2>{s.title}</h2>
                <p>{s.text}</p>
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
          <Reveal className="mc-shell services-cta__shell">
            <p className="eyebrow">Start Your Build</p>
            <h2>Tell us the car. We&apos;ll shape the service plan.</h2>
            <p>
              Send a quote with the service you need — we usually reply within 48 hours with an itemised AUD plan.
            </p>
            <Link to="/quote" className="mc-btn mc-btn-primary">Get A Quote</Link>
          </Reveal>
        </div>
      </section>
    </div>
  )
}
