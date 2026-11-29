import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api } from '../api/client'
import { useAuth } from './AuthContext'

const CartContext = createContext(null)
const EMPTY = { items: [], total: 0, item_count: 0 }

export function CartProvider({ children }) {
  const { user } = useAuth()
  const [cart, setCart] = useState(EMPTY)
  const isCustomer = user?.role === 'customer'

  const refresh = useCallback(async () => {
    if (!isCustomer) {
      setCart(EMPTY)
      return
    }
    try {
      setCart(await api.cart())
    } catch {
      setCart(EMPTY)
    }
  }, [isCustomer])

  useEffect(() => {
    refresh()
  }, [refresh, user?.id])

  const addItem = useCallback(async (productId, qty = 1) => {
    const updated = await api.addToCart(productId, qty)
    setCart(updated)
    return updated
  }, [])

  const value = useMemo(() => ({ cart, setCart, refresh, addItem }), [cart, refresh, addItem])
  return <CartContext.Provider value={value}>{children}</CartContext.Provider>
}

export const useCart = () => useContext(CartContext)
