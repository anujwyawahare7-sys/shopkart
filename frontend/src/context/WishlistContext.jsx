import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api } from '../api/client'
import { useAuth } from './AuthContext'

const WishlistContext = createContext(null)

export function WishlistProvider({ children }) {
  const { user } = useAuth()
  const [ids, setIds] = useState(() => new Set())
  const enabled = user?.role === 'customer'

  useEffect(() => {
    if (!enabled) {
      setIds(new Set())
      return
    }
    let active = true
    api
      .wishlistIds()
      .then((list) => active && setIds(new Set(list)))
      .catch(() => active && setIds(new Set()))
    return () => {
      active = false
    }
  }, [enabled, user?.id])

  const toggle = useCallback(
    async (productId) => {
      const saved = ids.has(productId)
      if (saved) await api.removeFromWishlist(productId)
      else await api.addToWishlist(productId)
      setIds((prev) => {
        const next = new Set(prev)
        if (saved) next.delete(productId)
        else next.add(productId)
        return next
      })
      return !saved
    },
    [ids],
  )

  const value = useMemo(() => ({ enabled, ids, has: (id) => ids.has(id), toggle }), [enabled, ids, toggle])
  return <WishlistContext.Provider value={value}>{children}</WishlistContext.Provider>
}

export const useWishlist = () => useContext(WishlistContext)
