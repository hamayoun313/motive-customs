/** Animated car wireframe from the original Motive Customs hero. */
export default function HeroVisual() {
  return (
    <div className="hero-visual" aria-hidden="true">
      <svg viewBox="0 0 900 420" preserveAspectRatio="xMidYMid meet">
        <g className="hv-rig">
          <path
            className="hv-line hv-draw"
            pathLength="1000"
            d="M 90,280 L 95,265 L 118,232 L 145,222 L 260,204 L 278,198
              L 332,128 L 348,118 L 556,118 L 582,130 L 650,196 L 668,206
              L 712,216 L 745,248 L 745,268 L 733,280 L 662,280 L 652,256
              L 612,234 L 572,234 L 532,256 L 522,280 L 338,280 L 328,256
              L 288,234 L 248,234 L 208,256 L 198,280 Z"
          />
          <path className="hv-line hv-draw" pathLength="1000" opacity=".7" d="M 262,204 L 300,205 L 640,203 L 668,206" />
          <path className="hv-line hv-draw" pathLength="1000" opacity=".5" d="M 300,205 L 348,160 L 556,160 L 600,203" />
          <path className="hv-line hv-draw" pathLength="1000" opacity=".4" d="M 460,205 L 450,280" />
          <path className="hv-line hv-draw" pathLength="1000" opacity=".8" d="M 298,196 L 316,188 L 318,200 Z" />

          <circle className="hv-line hv-draw" pathLength="1000" cx="273" cy="280" r="54" />
          <circle className="hv-rim hv-draw" pathLength="1000" cx="273" cy="280" r="29" />
          <circle className="hv-line hv-draw" pathLength="1000" cx="592" cy="280" r="54" />
          <circle className="hv-rim hv-draw" pathLength="1000" cx="592" cy="280" r="29" />

          <g className="hv-mod hv-mod-1">
            <path className="hv-mod-shape" d="M184,280 L198,250 L234,224 L302,224 L338,250 L352,280" />
            <path className="hv-mod-shape" d="M508,280 L522,250 L558,224 L626,224 L662,250 L676,280" />
          </g>

          <g className="hv-mod hv-mod-2">
            <circle className="hv-mod-rim" cx="273" cy="280" r="40" />
            <circle className="hv-mod-rim" cx="592" cy="280" r="40" />
            <g className="hv-spokes">
              <line x1="273" y1="288" x2="273" y2="306" />
              <line x1="265" y1="283" x2="248" y2="288" />
              <line x1="268" y1="274" x2="258" y2="259" />
              <line x1="278" y1="274" x2="288" y2="259" />
              <line x1="281" y1="283" x2="298" y2="288" />
              <line x1="592" y1="288" x2="592" y2="306" />
              <line x1="584" y1="283" x2="567" y2="288" />
              <line x1="587" y1="274" x2="577" y2="259" />
              <line x1="597" y1="274" x2="607" y2="259" />
              <line x1="600" y1="283" x2="617" y2="288" />
            </g>
          </g>

          <g className="hv-mod hv-mod-3">
            <path className="hv-mod-shape" d="M605,100 L675,100 L670,90 L610,90 Z" />
            <path className="hv-mod-shape" d="M615,98 L618,166" />
            <path className="hv-mod-shape" d="M662,98 L660,202" />
          </g>

          <g className="hv-mod hv-mod-4">
            <path className="hv-mod-shape" strokeWidth="4" d="M121,229 L150,219" />
          </g>
        </g>
      </svg>
    </div>
  )
}
