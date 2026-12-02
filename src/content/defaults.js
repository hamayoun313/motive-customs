/** Fallback copy when API content is unavailable. Keep in sync with backend default_content.py */
export const DEFAULT_PAGES = {
  site: {
    businessName: 'Motive Customs',
    footerBlurb:
      'Premium automotive customization — lighting, body kits, decals & graphics and brake caliper painting, built in-house.',
    address: '21 Ingrid Street, Dandenong VIC 3175',
    phone: '0469 821 658',
    phoneHref: 'tel:+61469821658',
    email: 'mehdibabayi2001@gmail.com',
    hoursInPerson: 'In-Person: 6:00 AM – 6:00 PM, Every Day',
    hoursOnline: 'Online: Open 24/7',
    serviceLabels: [
      'Lighting',
      'Body Kits',
      'Decals & Graphics',
      'Caliper Painting',
      'Exhaust Systems',
    ],
  },
  home: {
    heroEyebrow: 'Motive Customs',
    heroTitleBefore: 'Built for the',
    heroTitleEm: 'driven.',
    heroTitleAfter: 'Styled without limits.',
    heroLead:
      'Premium automotive customization — lighting, body kits, decals & graphics, caliper paint and exhaust, supplied and installed in-house.',
    heroPrimaryCta: 'Get A Quote',
    heroSecondaryCta: 'Custom Builds',
    heroImage: '/hero-porsche.webp',
    heroImageAlt: 'Black Porsche 911 GT3 RS — Motive Customs hero',
    marquee: [
      'Body Kits',
      'Lighting Upgrades',
      'Decals & Graphics',
      'Caliper Painting',
      'Exhaust',
      'Custom Builds',
    ],
    proof: [
      { id: 'years', num: '2+', label: 'Years Building' },
      { id: 'vehicles', num: '100+', label: 'Vehicles Done' },
      { id: 'inhouse', num: '100%', label: 'In-House Builds' },
      { id: 'rated', num: '5★', label: 'Client Rated' },
    ],
    lanesEyebrow: 'What We Build',
    lanesTitle: 'Three lanes. One standard.',
    lanesLink: 'View all services →',
    pillars: [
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
    ],
    featuredEyebrow: 'From The Shop',
    featuredTitle: 'Featured builds & parts',
    featuredLink: 'View catalogue →',
    workshopEyebrow: 'Any Make. Any Model.',
    workshopTitle: 'Ambient lighting & body kits for every driveway.',
    workshopLead:
      'Ute, sedan, SUV or hatch — we plan the look around your car, then supply and install with fitment checked at every stage.',
    workshopImage: '/images/stock/garage-workshop.jpg',
    workshopChecks: [
      'Supplied & installed in-house',
      'Itemised quote in AUD',
      'Walk-ins welcome in Dandenong, VIC',
    ],
    workshopPrimaryCta: 'Customise My Car',
    workshopSecondaryCta: 'Our story',
    ctaEyebrow: 'Start Your Build',
    ctaTitle: "Tell us the car. We'll engineer the identity.",
    ctaLead:
      'Send a quote or use the customise wizard — we usually reply within 48 hours with an itemised plan.',
    ctaButton: 'Get A Quote',
  },
  services: {
    eyebrow: 'Services',
    title: 'Every build starts with a service plan, not a guess.',
    lead: 'Five core services, supplied and installed in-house, from first consult to final detail.',
    primaryCta: 'Get A Quote',
    secondaryCta: 'Custom Builds',
    items: [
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
        text: "Cut-vinyl stripe kits and cargo graphics designed around your vehicle's panel lines, installed in-house.",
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
    ],
    ctaEyebrow: 'Start Your Build',
    ctaTitle: "Tell us the car. We'll shape the service plan.",
    ctaLead:
      'Send a quote with the service you need — we usually reply within 48 hours with an itemised AUD plan.',
    ctaButton: 'Get A Quote',
  },
  about: {
    eyebrow: 'About',
    title: 'A shop built by people who actually drive what they build.',
    lead: "Motive Customs started with one rule: every build has to be something we'd put our own name on.",
    primaryCta: 'Start Your Build',
    secondaryCta: 'Our Services',
    storyEyebrow: 'Our Story',
    storyTitle: 'From one truck in a garage to a full-service build shop.',
    storyText:
      'Motive Customs began the way most real shops do — with a personal project that turned into word-of-mouth work, that turned into a full shop. Today we run lighting, body styling, decals & graphics and brake caliper painting under one roof.',
    storyImage: '/images/stock/garage-workshop.jpg',
    storyCta: 'Start Your Build',
  },
  contact: {
    eyebrow: 'Contact',
    title: 'Come see the shop, or send us a message.',
    lead: "Walk-ins welcome during shop hours — or reach out below and we'll respond within one business day.",
    infoEyebrow: 'Get In Touch',
    infoTitle: 'Shop Information',
    formEyebrow: 'Send A Message',
    formTitle: "We'll get back to you fast.",
    formButton: 'Send Message',
  },
  shop: {
    eyebrow: 'Shop',
    title: 'Parts, lighting & graphics — sourced and tested by our build team.',
    lead: 'Every part is supplied and installed by our team. Ambient lighting and body kits are available for any make or model.',
  },
  quote: {
    eyebrow: 'Quote',
    title: 'Get your custom quote.',
    lead: 'Tell us what you want done — we usually reply within 48 hours with an itemised AUD quote.',
    button: 'Request Quote',
  },
  customise: {
    eyebrow: 'Customise',
    title: 'Customise your car, any make, any model.',
    lead: "Pick your car, choose upgrades and tell us the look. We'll reply with an itemised AUD quote.",
  },
}

export function deepMerge(base, overlay) {
  if (!overlay || typeof overlay !== 'object' || Array.isArray(overlay)) {
    return overlay === undefined ? base : overlay
  }
  if (!base || typeof base !== 'object' || Array.isArray(base)) {
    return overlay
  }
  const out = { ...base }
  for (const [key, value] of Object.entries(overlay)) {
    if (
      value
      && typeof value === 'object'
      && !Array.isArray(value)
      && base[key]
      && typeof base[key] === 'object'
      && !Array.isArray(base[key])
    ) {
      out[key] = deepMerge(base[key], value)
    } else {
      out[key] = value
    }
  }
  return out
}

export function mergePages(stored) {
  return deepMerge(DEFAULT_PAGES, stored || {})
}
