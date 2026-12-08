import MotiveActionButton, { MOTIVE_ACTION_STATES } from './MotiveActionButton'

export { MOTIVE_ACTION_STATES }

export function formatSecurePayLabel(amount, currency = 'AUD') {
  const n = Number(amount)
  if (!Number.isFinite(n)) return 'Pay securely'
  const value = n.toLocaleString('en-AU', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
  const code = String(currency || 'AUD').toUpperCase()
  return code === 'AUD'
    ? `Pay securely — $${value}`
    : `Pay securely — ${code} $${value}`
}

/** Map Stripe / network errors to calm, customer-safe copy. */
export function friendlyPaymentError(error) {
  if (!error) {
    return 'We could not complete this payment. Please try again.'
  }

  const code = error.code || error.decline_code || ''
  const type = error.type || ''

  const byCode = {
    card_declined: 'Your card was declined. Try another card or contact your bank.',
    expired_card: 'This card has expired. Please use a different card.',
    incorrect_cvc: 'The security code looks incorrect. Please check and try again.',
    incorrect_number: 'The card number looks incorrect. Please check and try again.',
    invalid_expiry_month: 'The expiry month looks incorrect. Please check and try again.',
    invalid_expiry_year: 'The expiry year looks incorrect. Please check and try again.',
    incomplete_number: 'Please enter your full card number.',
    incomplete_cvc: 'Please enter your card’s security code.',
    incomplete_expiry: 'Please enter your card’s expiry date.',
    processing_error: 'We could not process this payment just now. Please try again.',
    insufficient_funds: 'This card does not have enough funds for this purchase.',
    authentication_required: 'Your bank needs a quick verification before we can finish payment.',
    payment_intent_authentication_failure: 'Bank verification was not completed. You can try again.',
  }

  if (byCode[code]) return byCode[code]

  if (type === 'validation_error') {
    return error.message || 'Please check your payment details and try again.'
  }

  if (type === 'card_error') {
    return 'Your card could not be charged. Please try another card or contact your bank.'
  }

  // Prefer Stripe’s customer-facing message when it is already safe/short.
  const message = String(error.message || '').trim()
  if (message && message.length < 140 && !/pi_|secret|sk_|pk_/i.test(message)) {
    return message
  }

  return 'We could not complete this payment. Please try again.'
}

/**
 * Payment-tuned Motive action button.
 * Visual states stay in sync with the real Stripe lifecycle.
 */
export default function MotivePaymentButton({
  state = MOTIVE_ACTION_STATES.IDLE,
  amount,
  currency = 'AUD',
  statusMessage = '',
  errorMessage = '',
  showStatus = true,
  type = 'submit',
  form,
  disabled = false,
  className = '',
  onClick,
  ...rest
}) {
  const idleLabel = formatSecurePayLabel(amount, currency)

  const resolvedStatus = (() => {
    if (errorMessage) return ''
    if (statusMessage) return statusMessage
    switch (String(state)) {
      case MOTIVE_ACTION_STATES.PROCESSING:
      case MOTIVE_ACTION_STATES.VALIDATING:
        return 'Please keep this page open.'
      case MOTIVE_ACTION_STATES.AUTHENTICATION_REQUIRED:
        return 'Complete verification with your bank to finish payment.'
      case MOTIVE_ACTION_STATES.PENDING:
        return 'Payment is still confirming. Please keep this page open.'
      case MOTIVE_ACTION_STATES.SUCCESS:
        return 'Thank you for choosing Motive Customs.'
      default:
        return ''
    }
  })()

  return (
    <MotiveActionButton
      state={state}
      idleLabel={idleLabel}
      validatingLabel="Validating payment…"
      processingLabel="Processing payment…"
      authenticationLabel="Authentication required…"
      pendingLabel="Confirming payment…"
      successLabel="Payment successful"
      failedLabel="Payment failed — Try again"
      statusMessage={resolvedStatus}
      errorMessage={errorMessage}
      showStatus={showStatus}
      type={type}
      form={form}
      disabled={disabled}
      className={`mc-action--payment ${className}`.trim()}
      onClick={onClick}
      {...rest}
    />
  )
}
