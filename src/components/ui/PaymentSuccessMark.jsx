/**
 * Premium circular success mark for confirmation surfaces.
 */
export default function PaymentSuccessMark({ className = '', label = 'Payment successful' }) {
  return (
    <div className={`mc-success-mark ${className}`.trim()} role="img" aria-label={label}>
      <span className="mc-success-mark__ring" aria-hidden="true" />
      <span className="mc-success-mark__ring mc-success-mark__ring--delay" aria-hidden="true" />
      <span className="mc-success-mark__core" aria-hidden="true">
        <svg viewBox="0 0 48 48" fill="none">
          <circle className="mc-success-mark__circle" cx="24" cy="24" r="18" strokeWidth="2" />
          <path
            className="mc-success-mark__check"
            d="M15.5 24.5l5.8 5.8L33 18.2"
            strokeWidth="2.4"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
      </span>
    </div>
  )
}
