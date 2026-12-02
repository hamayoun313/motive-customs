import { Link } from 'react-router-dom'
import Reveal from '../components/Reveal'
import { useSiteContent } from '../content/ContentContext'

export default function About() {
  const { about } = useSiteContent()

  return (
    <div className="about-page">
      <section className="about-hero">
        <div className="page-wrap">
          <div className="about-hero__shell">
            <div className="about-hero__inner mc-lux-readability hero-enter">
              <p className="about-hero__eyebrow hero-enter__item" style={{ '--hero-delay': '0ms' }}>{about.eyebrow}</p>
              <h1 className="about-hero__title hero-enter__item" style={{ '--hero-delay': '60ms' }}>
                {about.title}
              </h1>
              <p className="about-hero__lead hero-enter__item" style={{ '--hero-delay': '120ms' }}>
                {about.lead}
              </p>
              <div className="about-hero__actions hero-enter__item" style={{ '--hero-delay': '180ms' }}>
                <Link to="/quote" className="mc-btn mc-btn-primary">{about.primaryCta}</Link>
                <Link to="/services" className="mc-btn mc-btn-ghost">{about.secondaryCta}</Link>
              </div>
            </div>
          </div>
        </div>
      </section>

      <section className="about-story">
        <div className="page-wrap">
          <Reveal as="article" className="about-panel">
            <div className="about-panel__media">
              <img src={about.storyImage} alt="Motive Customs build floor" />
            </div>
            <div className="about-panel__copy mc-lux-readability">
              <p className="about-panel__eyebrow">{about.storyEyebrow}</p>
              <h2 className="about-panel__title">{about.storyTitle}</h2>
              <p className="about-panel__text">{about.storyText}</p>
              <Link to="/quote" className="mc-btn mc-btn-primary about-panel__btn">
                {about.storyCta}
              </Link>
            </div>
          </Reveal>
        </div>
      </section>
    </div>
  )
}
