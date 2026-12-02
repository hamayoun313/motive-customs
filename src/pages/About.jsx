import { Link } from 'react-router-dom'
import Reveal from '../components/Reveal'

export default function About() {
  return (
    <div className="about-page">
      <section className="about-hero">
        <div className="page-wrap">
          <div className="about-hero__shell">
            <div className="about-hero__inner mc-lux-readability hero-enter">
              <p className="about-hero__eyebrow hero-enter__item" style={{ '--hero-delay': '0ms' }}>About</p>
              <h1 className="about-hero__title hero-enter__item" style={{ '--hero-delay': '60ms' }}>
                A shop built by people who actually drive what they build.
              </h1>
              <p className="about-hero__lead hero-enter__item" style={{ '--hero-delay': '120ms' }}>
                Motive Customs started with one rule: every build has to be something we&apos;d put our own name on.
              </p>
              <div className="about-hero__actions hero-enter__item" style={{ '--hero-delay': '180ms' }}>
                <Link to="/quote" className="mc-btn mc-btn-primary">Start Your Build</Link>
                <Link to="/services" className="mc-btn mc-btn-ghost">Our Services</Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="about-story">
        <div className="page-wrap">
          <Reveal as="article" className="about-panel">
            <div className="about-panel__media">
              <img src="/images/stock/garage-workshop.jpg" alt="Motive Customs build floor" />
            </div>
            <div className="about-panel__copy mc-lux-readability">
              <p className="about-panel__eyebrow">Our Story</p>
              <h2 className="about-panel__title">
                From one truck in a garage to a full-service build shop.
              </h2>
              <p className="about-panel__text">
                Motive Customs began the way most real shops do — with a personal project that turned into word-of-mouth work, that turned into a full shop. Today we run lighting, body styling, decals &amp; graphics and brake caliper painting under one roof.
              </p>
              <Link to="/quote" className="mc-btn mc-btn-primary about-panel__btn">
                Start Your Build
              </Link>
            </div>
          </Reveal>
        </div>
      </section>
    </div>
  )
}
