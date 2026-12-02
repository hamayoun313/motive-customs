import { useEffect, useState } from 'react'
import { Link } from 'react-router-dom'
import { fetchCatalogue } from '../api'
import ProductCard from '../components/ProductCard'
import Reveal from '../components/Reveal'

const MARQUEE = ['Body Kits', 'Lighting Upgrades', 'Decals & Graphics', 'Caliper Painting', 'Exhaust', 'Custom Builds']

const PILLARS = [
  {
    title: 'Lighting',
    text: 'Ambient kits, DRL modules and spotlights — wired clean so it looks factory.',
    image: '/images/stock/led-showroom.jpg',
    to: '/services',
  },
  {
    title: 'Body Kits',
    text: 'Lips, spoilers, diffusers and grilles fitted with panel gaps checked at every stage.',
    image: '/images/stock/widebody.jpg',
    to: '/services',
  },
  {
    title: 'Finishing',
    text: 'Decals, caliper paint and exhaust systems that pull the whole build together.',
    image: '/images/stock/caliper-amg-real.jpg',
    to: '/services',
  },
]

const PROOF = [
  {
    num: '2+',
    label: 'Years Building',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <circle cx="12" cy="12" r="8.25" stroke="currentColor" strokeWidth="1.5" />
        <path d="M12 7.5V12l3 2" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
      </svg>
    ),
  },
  {
    num: '100+',
    label: 'Vehicles Done',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M4 15.5h16v2.25a1.5 1.5 0 01-1.5 1.5h-13A1.5 1.5 0 014 17.75V15.5z" stroke="currentColor" strokeWidth="1.5" />
        <path d="M6.5 15.5l1.4-5.2A2 2 0 019.8 8.5h4.4a2 2 0 011.9 1.8l1.4 5.2" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
        <circle cx="7.5" cy="17.25" r="1" fill="currentColor" />
        <circle cx="16.5" cy="17.25" r="1" fill="currentColor" />
      </svg>
    ),
  },
  {
    num: '100%',
    label: 'In-House Builds',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M4.5 10.5 12 5l7.5 5.5V19a1 1 0 01-1 1h-4.5v-5h-4v5H5.5a1 1 0 01-1-1v-8.5z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
      </svg>
    ),
  },
  {
    num: '5★',
    label: 'Client Rated',
    icon: (
      <svg viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <path d="M12 4.5l2.2 4.45 4.9.72-3.55 3.46.84 4.88L12 15.7l-4.39 2.31.84-4.88L4.9 9.67l4.9-.72L12 4.5z" stroke="currentColor" strokeWidth="1.5" strokeLinejoin="round" />
      </svg>
    ),
  },
]

function CheckIcon() {
  return (
    <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <circle cx="10" cy="10" r="9" stroke="currentColor" strokeWidth="1.5" />
      <path d="M6 10.2 8.6 12.8 14 7.4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

function ArrowIcon() {
  return (
    <svg className="mc-btn__arrow" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M3 8h9M8.5 4.5 12 8l-3.5 3.5" stroke="currentColor" strokeWidth="1.5" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

function BuildIcon() {
  return (
    <svg className="mc-btn__arrow" viewBox="0 0 16 16" fill="none" aria-hidden="true">
      <path d="M10.2 2.6 13.4 5.8M8.6 4.2l3.2 3.2M2.5 13.5l5.1-5.1 1.9 1.9-5.1 5.1H2.5v-1.9Z" stroke="currentColor" strokeWidth="1.35" strokeLinecap="round" strokeLinejoin="round" />
      <path d="M9.4 7.8c.7.9 1.9 1.2 3 .7l.9-.4-.9-1.1-.4.2c-.5.2-1.1.1-1.5-.3-.4-.4-.5-1-.3-1.5l.2-.4-1.1-.9-.4.9c-.5 1.1-.2 2.3.7 3Z" stroke="currentColor" strokeWidth="1.35" strokeLinecap="round" strokeLinejoin="round" />
    </svg>
  )
}

export default function Home() {
  const [featured, setFeatured] = useState([])
  const [currency, setCurrency] = useState('AUD')

  useEffect(() => {
    fetchCatalogue()
      .then((data) => {
        setCurrency(data.settings?.currency || 'AUD')
        const list = (data.products || []).filter((p) => p.featured).slice(0, 4)
        setFeatured(list.length ? list : (data.products || []).slice(0, 4))
      })
      .catch(() => {})
  }, [])

  return (
    <>
      <section className="home-hero">
        <div className="page-wrap">
          <div className="home-hero__shell">
            <div className="home-hero__surface" aria-hidden="true" />
            <div className="home-hero__grid">
              <div className="home-hero__copy hero-enter">
                <p className="eyebrow hero-enter__item" style={{ '--hero-delay': '0ms' }}>Motive Customs</p>
                <h1 className="hero-enter__item" style={{ '--hero-delay': '60ms' }}>
                  Built for the <em>driven.</em>
                  {' '}
                  Styled without limits.
                </h1>
                <p className="home-hero__lead hero-enter__item" style={{ '--hero-delay': '120ms' }}>
                  Premium automotive customization — lighting, body kits, decals & graphics, caliper paint and exhaust, supplied and installed in-house.
                </p>
                <div className="home-hero__actions hero-enter__item" style={{ '--hero-delay': '180ms' }}>
                  <Link to="/quote" className="mc-btn mc-btn-primary">
                    Get A Quote <ArrowIcon />
                  </Link>
                  <Link to="/customise" className="mc-btn mc-btn-ghost">
                    <BuildIcon /> Custom Builds
                  </Link>
                </div>
              </div>

              <div className="home-hero__media home-hero__media--porsche hero-enter__item" style={{ '--hero-delay': '100ms' }}>
                <img
                  src="/hero-porsche.webp?v=4"
                  alt="Black Porsche 911 GT3 RS — Motive Customs hero"
                  width="1024"
                  height="512"
                  loading="eager"
                  fetchPriority="high"
                  decoding="async"
                />
              </div>
            </div>
          </div>

          <Reveal className="home-proof" aria-label="Shop credentials">
            {PROOF.map((item, i) => (
              <div key={item.label} className="home-proof__item" style={{ transitionDelay: `${i * 50}ms` }}>
                <div className="home-proof__icon" aria-hidden="true">{item.icon}</div>
                <div className="home-proof__text">
                  <strong>{item.num}</strong>
                  <span>{item.label}</span>
                </div>
              </div>
            ))}
          </Reveal>
        </div>
      </section>

      <div className="page-wrap">
        <div className="marquee-bar" aria-hidden="true">
          <div className="marquee-track">
            {[...MARQUEE, ...MARQUEE, ...MARQUEE, ...MARQUEE].map((label, i) => (
              <span key={`${label}-${i}`}><b>{label}</b></span>
            ))}
          </div>
        </div>
      </div>

      <Reveal as="section" className="home-section">
        <div className="page-wrap">
          <div className="mc-shell home-section__shell">
            <div className="home-section__head">
              <div>
                <p className="eyebrow">What We Build</p>
                <h2 className="home-section__title">Three lanes. One standard.</h2>
              </div>
              <Link to="/services" className="home-text-link mc-soft-link">View all services →</Link>
            </div>
            <div className="home-lanes">
              {PILLARS.map((item) => (
                <article key={item.title} className="home-lane">
                  <div className="home-lane__media">
                    <img src={item.image} alt="" loading="lazy" decoding="async" width="640" height="400" />
                  </div>
                  <div className="home-lane__body">
                    <div className="home-lane__copy">
                      <h3>{item.title}</h3>
                      <p>{item.text}</p>
                    </div>
                    <Link to={item.to} className="home-lane__go" aria-label={`${item.title} services`}>
                      <svg viewBox="0 0 20 20" width="20" height="20" fill="none" aria-hidden="true">
                        <path d="M4 10h11M10.5 5.5 15 10l-4.5 4.5" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
                      </svg>
                    </Link>
                  </div>
                </article>
              ))}
            </div>
          </div>
        </div>
      </Reveal>

      <section className="home-section home-section--open">
        <div className="page-wrap">
          <Reveal className="home-section__head home-section__head--bare">
            <div>
              <p className="eyebrow">From The Shop</p>
              <h2 className="home-section__title home-section__title--wide">Featured builds & parts</h2>
            </div>
            <Link to="/shop" className="home-text-link mc-soft-link">View catalogue →</Link>
          </Reveal>
          <div className="home-catalogue">
            {featured.map((p, i) => (
              <Reveal key={p.id} delay={i * 50}>
                <ProductCard product={p} currency={currency} variant="premium" />
              </Reveal>
            ))}
          </div>
        </div>
      </section>

      <Reveal as="section" className="home-section">
        <div className="page-wrap">
          <div className="home-workshop">
            <div className="home-workshop__media">
              <img
                src="/images/stock/garage-workshop.jpg"
                alt="Motive Customs workshop"
                loading="lazy"
                decoding="async"
                width="960"
                height="720"
              />
            </div>
            <div className="home-workshop__copy">
              <p className="eyebrow home-workshop__eyebrow">Any Make. Any Model.</p>
              <h2 className="home-section__title home-workshop__title">
                Ambient lighting & body kits for every driveway.
              </h2>
              <p className="home-workshop__lead">
                Ute, sedan, SUV or hatch — we plan the look around your car, then supply and install with fitment checked at every stage.
              </p>
              <ul className="check-list home-workshop__checks">
                <li><CheckIcon /> Supplied & installed in-house</li>
                <li><CheckIcon /> Itemised quote in AUD</li>
                <li><CheckIcon /> Walk-ins welcome in Dandenong, VIC</li>
              </ul>
              <div className="home-workshop__actions">
                <Link to="/customise" className="mc-btn mc-btn-primary mc-btn-lg">
                  Customise My Car <ArrowIcon />
                </Link>
                <Link to="/about" className="mc-btn mc-btn-ghost mc-btn-lg">Our story</Link>
              </div>
            </div>
          </div>
        </div>
      </Reveal>

      <Reveal as="section" className="home-section home-section--cta">
        <div className="page-wrap">
          <div className="home-cta">
            <p className="eyebrow home-cta__eyebrow">Start Your Build</p>
            <h2 className="home-section__title home-cta__title">
              Tell us the car. We&apos;ll engineer the identity.
            </h2>
            <p className="home-cta__lead">
              Send a quote or use the customise wizard — we usually reply within 48 hours with an itemised plan.
            </p>
            <Link to="/quote" className="mc-btn mc-btn-primary mc-btn-lg home-cta__btn">
              Get A Quote <ArrowIcon />
            </Link>
          </div>
        </div>
      </Reveal>
    </>
  )
}
