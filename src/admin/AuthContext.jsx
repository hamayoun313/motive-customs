import { createContext, useContext, useEffect, useMemo, useState } from 'react'
import { adminApi, getToken, setToken } from './api'

const AuthContext = createContext(null)

export function AdminAuthProvider({ children }) {
  const [user, setUser] = useState(null)
  const [booting, setBooting] = useState(true)

  useEffect(() => {
    const token = getToken()
    if (!token) {
      setBooting(false)
      return
    }
    adminApi.me()
      .then(setUser)
      .catch(() => {
        setToken('')
        setUser(null)
      })
      .finally(() => setBooting(false))
  }, [])

  const value = useMemo(() => ({
    user,
    booting,
    async login(username, password) {
      const data = await adminApi.login(username, password)
      setToken(data.token)
      setUser({ username: data.username, is_superuser: data.is_superuser })
      return data
    },
    async logout() {
      try { await adminApi.logout() } catch { /* ignore */ }
      setToken('')
      setUser(null)
    },
  }), [user, booting])

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAdminAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAdminAuth outside provider')
  return ctx
}
