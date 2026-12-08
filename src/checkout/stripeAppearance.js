/** Stripe Appearance API configs synced to Motive Customs theme. */
export function stripeAppearance(theme) {
  const dark = theme === 'dark'

  return {
    theme: dark ? 'night' : 'stripe',
    labels: 'above',
    variables: {
      fontFamily: '"Manrope", system-ui, -apple-system, sans-serif',
      fontSizeBase: '15px',
      borderRadius: '8px',
      spacingUnit: '4px',
      colorPrimary: dark ? '#F5F5F5' : '#111111',
      colorBackground: dark ? '#121212' : '#FFFFFF',
      colorText: dark ? '#F5F5F5' : '#111111',
      colorTextSecondary: dark ? '#A3A3A3' : '#666666',
      colorTextPlaceholder: dark ? '#737373' : '#8A8A8A',
      colorDanger: dark ? '#E57373' : '#C62828',
      colorSuccess: dark ? '#81C784' : '#237A48',
      accessibleColorOnColorPrimary: dark ? '#111111' : '#FFFFFF',
      tabIconSelectedColor: dark ? '#F5F5F5' : '#111111',
      tabIconHoverColor: dark ? '#D4D4D4' : '#333333',
      logoColor: dark ? 'light' : 'dark',
    },
    rules: {
      '.Tab': {
        border: dark ? '1px solid #303030' : '1px solid #E1E1DF',
        backgroundColor: dark ? '#191919' : '#F7F7F5',
        boxShadow: 'none',
        padding: '12px 14px',
      },
      '.Tab:hover': {
        backgroundColor: dark ? '#1F1F1F' : '#EEEEEC',
        borderColor: dark ? '#404040' : '#D0D0CE',
      },
      '.Tab--selected, .Tab--selected:hover, .Tab--selected:focus': {
        backgroundColor: dark ? '#121212' : '#FFFFFF',
        borderColor: dark ? '#F5F5F5' : '#111111',
        boxShadow: 'none',
        color: dark ? '#F5F5F5' : '#111111',
      },
      '.TabLabel': {
        fontWeight: '600',
        fontSize: '13px',
        letterSpacing: '0.01em',
      },
      '.Label': {
        fontWeight: '500',
        fontSize: '13px',
        color: dark ? '#A3A3A3' : '#666666',
        marginBottom: '6px',
      },
      '.Input': {
        backgroundColor: dark ? '#191919' : '#FFFFFF',
        border: dark ? '1px solid #303030' : '1px solid #E1E1DF',
        boxShadow: 'none',
        padding: '14px 14px',
        color: dark ? '#F5F5F5' : '#111111',
        lineHeight: '1.4',
      },
      '.Input:hover': {
        borderColor: dark ? '#454545' : '#C8C8C6',
      },
      '.Input:focus': {
        borderColor: dark ? '#F5F5F5' : '#111111',
        boxShadow: dark
          ? '0 0 0 1px #F5F5F5'
          : '0 0 0 1px #111111',
      },
      '.Input--invalid': {
        borderColor: dark ? '#E57373' : '#C62828',
        boxShadow: 'none',
        color: dark ? '#F5F5F5' : '#111111',
      },
      '.Error': {
        fontSize: '12px',
        color: dark ? '#E57373' : '#C62828',
      },
      '.Block': {
        backgroundColor: dark ? '#121212' : '#FFFFFF',
        border: dark ? '1px solid #303030' : '1px solid #E1E1DF',
        boxShadow: 'none',
        padding: '16px',
      },
      '.CheckboxInput': {
        backgroundColor: dark ? '#191919' : '#FFFFFF',
        borderColor: dark ? '#303030' : '#E1E1DF',
      },
      '.CheckboxInput--checked': {
        backgroundColor: dark ? '#F5F5F5' : '#111111',
        borderColor: dark ? '#F5F5F5' : '#111111',
      },
      '.CheckboxLabel': {
        color: dark ? '#A3A3A3' : '#666666',
        fontSize: '13px',
      },
      '.AccordionItem': {
        backgroundColor: dark ? '#121212' : '#FFFFFF',
        border: dark ? '1px solid #303030' : '1px solid #E1E1DF',
        boxShadow: 'none',
      },
      '.Link': {
        color: dark ? '#F5F5F5' : '#111111',
      },
    },
  }
}
