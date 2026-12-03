import { createContext, useContext, useEffect, useMemo, useState } from 'react'

const STORAGE_KEY = 'mc_cart'
const CartContext = createContext(null)

function readCart() {
  try {
    const raw = localStorage.getItem(STORAGE_KEY)
    const parsed = raw ? JSON.parse(raw) : []
    return Array.isArray(parsed) ? parsed : []
  } catch {
    return []
  }
}

export function payableAmount(product) {
  if (product?.price == null || product.price === '') return null
  const raw = product.onSale && product.salePrice != null && product.salePrice !== ''
    ? product.salePrice
    : product.price
  const amount = Number(raw)
  return Number.isFinite(amount) ? amount : null
}

export function CartProvider({ children }) {
  const [items, setItems] = useState(readCart)

  useEffect(() => {
    try {
      localStorage.setItem(STORAGE_KEY, JSON.stringify(items))
    } catch {
      /* ignore private-mode storage failures */
    }
  }, [items])

  const value = useMemo(() => {
    const count = items.reduce((sum, item) => sum + item.quantity, 0)
    const total = items.reduce((sum, item) => sum + item.unitPrice * item.quantity, 0)
    const currency = items[0]?.currency || 'AUD'

    return {
      items,
      count,
      total,
      currency,
      addItem(item, quantity = 1) {
        const qty = Math.max(1, Math.min(9, Number(quantity) || 1))
        setItems((current) => {
          const existing = current.find((entry) => entry.id === item.id)
          if (!existing) return [...current, { ...item, quantity: qty }]
          return current.map((entry) => (
            entry.id === item.id
              ? { ...entry, ...item, quantity: Math.min(9, entry.quantity + qty) }
              : entry
          ))
        })
      },
      setQuantity(id, quantity) {
        const qty = Math.max(1, Math.min(9, Number(quantity) || 1))
        setItems((current) => current.map((entry) => (
          entry.id === id ? { ...entry, quantity: qty } : entry
        )))
      },
      removeItem(id) {
        setItems((current) => current.filter((entry) => entry.id !== id))
      },
      clear() {
        setItems((current) => (current.length ? [] : current))
      },
    }
  }, [items])

  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}

export function useCart() {
  const ctx = useContext(CartContext)
  if (!ctx) throw new Error('useCart outside CartProvider')
  return ctx
}
