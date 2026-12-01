import { Link } from 'react-router-dom'
import PageShell from '../components/PageShell'
import Reveal from '../components/Reveal'

export default function About() {
  return (
    <PageShell
      crumb="About"
      eyebrow="About"
      title="A shop built by people who actually drive what they build."
      lead="Motive Customs started with one rule: every build has to be something we'd put our own name on."
      actions={(
        <>
          <Link to="/quote" className="mc-btn mc-btn-primary">Start Your Build</Link>
          <Link to="/services" className="mc-btn mc-btn-ghost">Our Services</Link>
        </>
      )}
    >
      <section className="lux-section">
        <div className="page-wrap">
          <Reveal className="mc-shell lux-split">
            <div className="lux-split__media mc-media">
              <img src="/images/stock/garage-workshop.jpg" alt="Motive Customs build floor" />
            </div>
            <div className="lux-split__copy mc-inset-panel">
              <p className="eyebrow">Our Story</p>
              <h2>From one truck in a garage to a full-service build shop.</h2>
              <p>
                Motive Customs began the way most real shops do — with a personal project that turned into word-of-mouth work, that turned into a full shop. Today we run lighting, body styling, decals & graphics and brake caliper painting under one roof.
              </p>
              <Link to="/quote" className="mc-btn mc-btn-primary mt-6 self-start">
                Start Your Build
              </Link>
            </div>
          </Reveal>
        </div>
      </section>
    </PageShell>
  )
}
