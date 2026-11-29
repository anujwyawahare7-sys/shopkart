import { createContext, useCallback, useContext, useEffect, useMemo, useState } from 'react'
import { api, tokenStore } from '../api/client'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(Boolean(tokenStore.get()))

  const refreshUser = useCallback(async () => {
    if (!tokenStore.get()) return null
    try {
      const me = await api.me()
      setUser(me)
      return me
    } catch {
      setUser(null)
      return null
    }
  }, [])

  useEffect(() => {
    refreshUser().finally(() => setLoading(false))
    const onLogout = () => setUser(null)
    window.addEventListener('auth:logout', onLogout)
    return () => window.removeEventListener('auth:logout', onLogout)
  }, [refreshUser])

  const handleAuth = (data) => {
    tokenStore.set(data.access_token)
    setUser(data.user)
    return data.user
  }

  const login = useCallback(async (email, password, role) => handleAuth(await api.login({ email, password, role })), [])
  const signup = useCallback(async (payload) => handleAuth(await api.signup(payload)), [])
  const logout = useCallback(() => {
    tokenStore.clear()
    setUser(null)
  }, [])

  const value = useMemo(
    () => ({ user, loading, login, signup, logout, refreshUser, setUser }),
    [user, loading, login, signup, logout, refreshUser],
  )
  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export const useAuth = () => useContext(AuthContext)
