import { useId } from 'react'

export const MOTIVE_ACTION_STATES = Object.freeze({
  IDLE: 'idle',
  VALIDATING: 'validating',
  PROCESSING: 'processing',
  AUTHENTICATION_REQUIRED: 'authentication_required',
  PENDING: 'pending',
  SUCCESS: 'success',
  FAILED: 'failed',
})

const LOCKED_STATES = new Set([
  MOTIVE_ACTION_STATES.VALIDATING,
  MOTIVE_ACTION_STATES.PROCESSING,
  MOTIVE_ACTION_STATES.PENDING,
  MOTIVE_ACTION_STATES.SUCCESS,
])

function LockIcon() {
  return (
    <svg className="mc-action-btn__icon mc-action-btn__icon--lock" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="5" y="11" width="14" height="10" rx="2.2" stroke="currentColor" strokeWidth="1.7" />
      <path d="M8.2 11V8.1a3.8 3.8 0 0 1 7.6 0V11" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
    </svg>
  )
}

function SpinnerIcon() {
  return (
    <span className="mc-action-btn__spinner" aria-hidden="true">
      <svg viewBox="0 0 40 40" fill="none">
        <circle className="mc-action-btn__spinner-track" cx="20" cy="20" r="14" strokeWidth="3" />
        <circle className="mc-action-btn__spinner-arc" cx="20" cy="20" r="14" strokeWidth="3" strokeLinecap="round" />
      </svg>
    </span>
  )
}

function CheckIcon() {
  return (
    <svg className="mc-action-btn__icon mc-action-btn__icon--check" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        className="mc-action-btn__check-path"
        d="M5.5 12.5l4.2 4.2L18.5 7.5"
        stroke="currentColor"
        strokeWidth="2.2"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function ErrorIcon() {
  return (
    <svg className="mc-action-btn__icon mc-action-btn__icon--error" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="12" r="8.25" stroke="currentColor" strokeWidth="1.7" />
      <path d="M12 8v5.2" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" />
      <circle cx="12" cy="16.2" r="1" fill="currentColor" />
    </svg>
  )
}

function AuthIcon() {
  return (
    <svg className="mc-action-btn__icon mc-action-btn__icon--auth" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <rect x="4.5" y="7" width="15" height="12" rx="2.2" stroke="currentColor" strokeWidth="1.7" />
      <path d="M8 7V5.8a4 4 0 0 1 8 0V7" stroke="currentColor" strokeWidth="1.7" strokeLinecap="round" />
      <circle cx="12" cy="13" r="1.6" fill="currentColor" />
    </svg>
  )
}

function resolveIcon(state, customIcon) {
  if (customIcon) return customIcon
  switch (state) {
    case MOTIVE_ACTION_STATES.SUCCESS:
      return <CheckIcon />
    case MOTIVE_ACTION_STATES.FAILED:
      return <ErrorIcon />
    case MOTIVE_ACTION_STATES.AUTHENTICATION_REQUIRED:
      return <AuthIcon />
    case MOTIVE_ACTION_STATES.VALIDATING:
    case MOTIVE_ACTION_STATES.PROCESSING:
    case MOTIVE_ACTION_STATES.PENDING:
      return <SpinnerIcon />
    default:
      return <LockIcon />
  }
}

/**
 * Motive UI — reusable stateful action button.
 * Foundations for payment, bag, quote, booking and similar actions.
 */
export default function MotiveActionButton({
  state = MOTIVE_ACTION_STATES.IDLE,
  idleLabel = 'Continue',
  validatingLabel = 'Validating…',
  processingLabel = 'Processing…',
  authenticationLabel = 'Authentication required…',
  pendingLabel = 'Confirming…',
  successLabel = 'Success',
  failedLabel = 'Try again',
  statusMessage = '',
  errorMessage = '',
  showStatus = true,
  showIcon = true,
  icon = null,
  type = 'button',
  form,
  disabled = false,
  className = '',
  onClick,
  'aria-label': ariaLabel,
  ...rest
}) {
  const statusId = useId()
  const normalized = String(state || MOTIVE_ACTION_STATES.IDLE).toLowerCase()
  const locked = LOCKED_STATES.has(normalized)
  const isFailed = normalized === MOTIVE_ACTION_STATES.FAILED
  const isSuccess = normalized === MOTIVE_ACTION_STATES.SUCCESS
  const isPending = normalized === MOTIVE_ACTION_STATES.PENDING
  const isAuth = normalized === MOTIVE_ACTION_STATES.AUTHENTICATION_REQUIRED
  const isProcessing =
    normalized === MOTIVE_ACTION_STATES.PROCESSING
    || normalized === MOTIVE_ACTION_STATES.VALIDATING
    || isAuth
    || isPending

  const label = (() => {
    switch (normalized) {
      case MOTIVE_ACTION_STATES.VALIDATING:
        return validatingLabel
      case MOTIVE_ACTION_STATES.PROCESSING:
        return processingLabel
      case MOTIVE_ACTION_STATES.AUTHENTICATION_REQUIRED:
        return authenticationLabel
      case MOTIVE_ACTION_STATES.PENDING:
        return pendingLabel
      case MOTIVE_ACTION_STATES.SUCCESS:
        return successLabel
      case MOTIVE_ACTION_STATES.FAILED:
        return failedLabel
      default:
        return idleLabel
    }
  })()

  const supporting = errorMessage || statusMessage
  const liveMessage = errorMessage
    || (isSuccess || isPending || isAuth || isProcessing ? statusMessage || label : '')

  return (
    <div className={`mc-action ${className}`.trim()}>
      <button
        type={type}
        form={form}
        className={[
          'mc-action-btn',
          `is-${normalized}`,
          locked || isAuth ? 'is-busy' : '',
          isFailed ? 'is-failed' : '',
          isSuccess ? 'is-success' : '',
        ].filter(Boolean).join(' ')}
        disabled={disabled || locked}
        aria-busy={locked || isAuth ? 'true' : 'false'}
        aria-disabled={disabled || locked ? 'true' : undefined}
        aria-describedby={showStatus && supporting ? statusId : undefined}
        aria-label={ariaLabel || undefined}
        onClick={onClick}
        {...rest}
      >
        <span className="mc-action-btn__glow" aria-hidden="true" />
        <span className="mc-action-btn__content">
          {showIcon ? (
            <span className="mc-action-btn__icon-slot" aria-hidden="true">
              {resolveIcon(normalized, icon)}
            </span>
          ) : null}
          <span className="mc-action-btn__label">{label}</span>
        </span>
      </button>

      {showStatus ? (
        <p
          id={statusId}
          className={[
            'mc-action__status',
            supporting ? 'is-visible' : '',
            errorMessage ? 'is-error' : '',
            isSuccess ? 'is-success' : '',
          ].filter(Boolean).join(' ')}
          role={errorMessage ? 'alert' : 'status'}
          aria-live="polite"
        >
          {supporting || liveMessage || '\u00A0'}
        </p>
      ) : null}
    </div>
  )
}
