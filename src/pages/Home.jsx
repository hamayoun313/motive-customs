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
  },
  {
    title: 'Body Kits',
    text: 'Lips, spoilers, diffusers and grilles fitted with panel gaps checked at every stage.',
    image: '/images/stock/widebody.jpg',
  },
  {
    title: 'Finishing',
    text: 'Decals, caliper paint and exhaust systems that pull the whole build together.',
    image: '/images/stock/caliper-paint.jpg',
  },
]

const PROOF = [
  { num: '2+', label: 'Years Building' },
  { num: '100+', label: 'Vehicles Done' },
  { num: '100%', label: 'In-House Builds' },
  { num: '5★', label: 'Client Rated' },
]

function CheckIcon() {
  return (
    <svg viewBox="0 0 20 20" fill="none" aria-hidden="true">
      <circle cx="10" cy="10" r="9" stroke="currentColor" strokeWidth="1.5" />
      <path d="M6 10.2 8.6 12.8 14 7.4" stroke="currentColor" strokeWidth="1.6" strokeLinecap="round" strokeLinejoin="round" />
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
          <div className="mc-shell home-hero__shell">
            <div className="home-hero__grid">
              <div className="home-hero__copy hero-enter">
                <p className="eyebrow">Motive Customs</p>
                <h1>
                  Built for the <em>driven.</em>
                  <br />
                  Styled without limits.
                </h1>
                <p className="home-hero__lead">
                  Premium automotive customization — lighting, body kits, decals & graphics, caliper paint and exhaust, supplied and installed in-house.
                </p>
                <div className="home-hero__actions">
                  <Link to="/quote" className="mc-btn mc-btn-primary">Get A Quote</Link>
                  <Link to="/customise" className="mc-btn mc-btn-ghost">Custom Builds</Link>
                </div>
              </div>

              <div className="home-hero__media">
                <img src="/images/stock/hero-car.jpg" alt="Customised vehicle at Motive Customs" />
              </div>
            </div>

            <div className="home-proof" aria-label="Shop credentials">
              {PROOF.map((item) => (
                <div key={item.label} className="home-proof__item mc-soft-tile">
                  <strong>{item.num}</strong>
                  <span>{item.label}</span>
                </div>
              ))}
            </div>
          </div>
        </div>
      </section>

      <div className="marquee-bar" aria-hidden="true">
        <div className="marquee-track">
          {[...MARQUEE, ...MARQUEE, ...MARQUEE, ...MARQUEE].map((label, i) => (
            <span key={`${label}-${i}`}><b>{label}</b></span>
          ))}
        </div>
      </div>

      <Reveal as="section" className="home-section">
        <div className="page-wrap">
          <div className="mc-shell home-section__shell">
            <div className="home-section__head">
              <div>
                <p className="eyebrow">What We Build</p>
                <h2 className="home-section__title">
                  Three lanes. One standard.
                </h2>
              </div>
              <Link to="/services" className="home-text-link mc-soft-link">View all services →</Link>
            </div>
            <div className="home-lanes">
              {PILLARS.map((item) => (
                <article key={item.title} className="home-lane">
                  <div className="home-lane__media">
                    <img src={item.image} alt="" />
                  </div>
                  <div className="home-lane__body">
                    <h3>{item.title}</h3>
                    <p>{item.text}</p>
                  </div>
                </article>
              ))}
            </div>
          </div>
        </div>
      </Reveal>

      <section className="home-section home-section--surface">
        <div className="page-wrap">
          <div className="mc-shell home-section__shell">
            <Reveal className="home-section__head">
              <div>
                <p className="eyebrow">From The Shop</p>
                <h2 className="home-section__title">
                  Featured builds & parts
                </h2>
              </div>
              <Link to="/shop" className="home-text-link mc-soft-link">View catalogue →</Link>
            </Reveal>
            <div className="home-catalogue">
              {featured.map((p, i) => (
                <Reveal key={p.id} delay={i * 70}>
                  <ProductCard product={p} currency={currency} />
                </Reveal>
              ))}
            </div>
          </div>
        </div>
      </section>

      <Reveal as="section" className="home-section">
        <div className="page-wrap">
          <div className="mc-shell home-workshop home-section__shell">
            <div className="home-workshop__media mc-media">
              <img
                src="/images/stock/garage-workshop.jpg"
                alt="Motive Customs workshop"
              />
            </div>
            <div className="home-workshop__copy mc-inset-panel">
              <p className="eyebrow">Any Make. Any Model.</p>
              <h2 className="home-section__title">
                Ambient lighting & body kits for every driveway.
              </h2>
              <p className="home-workshop__lead">
                Ute, sedan, SUV or hatch — we plan the look around your car, then supply and install with fitment checked at every stage.
              </p>
              <ul className="check-list">
                <li><CheckIcon /> Supplied & installed in-house</li>
                <li><CheckIcon /> Itemised quote in AUD</li>
                <li><CheckIcon /> Walk-ins welcome in Dandenong, VIC</li>
              </ul>
              <div className="home-workshop__actions">
                <Link to="/customise" className="mc-btn mc-btn-primary">Customise My Car</Link>
                <Link to="/about" className="mc-btn mc-btn-ghost">Our story</Link>
              </div>
            </div>
          </div>
        </div>
      </Reveal>

      <Reveal as="section" className="home-section home-section--surface">
        <div className="page-wrap">
          <div className="home-cta mc-shell">
            <p className="eyebrow">Start Your Build</p>
            <h2 className="home-section__title home-cta__title">
              Tell us the car. We&apos;ll engineer the identity.
            </h2>
            <p className="home-cta__lead">
              Send a quote or use the customise wizard — we usually reply within 48 hours with an itemised plan.
            </p>
            <Link to="/quote" className="mc-btn mc-btn-primary">Get A Quote</Link>
          </div>
        </div>
      </Reveal>
    </>
  )
}
