import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import {
  getCurrentUser,
  getStoredToken,
  loginUser,
  registerUser,
  setStoredToken,
} from '../services/api'

const AuthContext = createContext(null)

export function AuthProvider({ children }) {
  const [token, setToken] = useState(() => getStoredToken())
  const [user, setUser] = useState(null)
  const [loading, setLoading] = useState(() => Boolean(getStoredToken()))

  const logout = useCallback(() => {
    setStoredToken('')
    setToken('')
    setUser(null)
  }, [])

  useEffect(() => {
    const handleUnauthorized = () => {
      logout()
    }
    window.addEventListener('brandcraft:unauthorized', handleUnauthorized)
    return () => window.removeEventListener('brandcraft:unauthorized', handleUnauthorized)
  }, [logout])

  useEffect(() => {
    if (!token) {
      setLoading(false)
      setUser(null)
      return
    }
    let active = true
    setLoading(true)
    getCurrentUser()
      .then((userData) => {
        if (active) setUser(userData)
      })
      .catch(() => {
        if (active) {
          setStoredToken('')
          setToken('')
          setUser(null)
        }
      })
      .finally(() => {
        if (active) setLoading(false)
      })
    return () => {
      active = false
    }
  }, [token])

  const login = useCallback(async (email, password) => {
    const res = await loginUser({ email, password })
    setStoredToken(res.access_token)
    setToken(res.access_token)
    setUser(res.user)
    return res
  }, [])

  const register = useCallback(async ({ name, email, password, business_role, preferred_language }) => {
    await registerUser({ name, email, password, business_role, preferred_language })
    return login(email, password)
  }, [login])

  return (
    <AuthContext.Provider
      value={{
        user,
        token,
        loading,
        isAuthenticated: Boolean(token && user),
        login,
        register,
        logout,
      }}
    >
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used inside AuthProvider')
  }
  return ctx
}
