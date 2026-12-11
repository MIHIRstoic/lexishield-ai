import { createContext, useContext, useMemo, useState } from 'react'
import type { PropsWithChildren } from 'react'
import toast from 'react-hot-toast'

export const MOCK_USER = {
  name: 'Alex Rivera',
  email: 'alex.rivera@legaltech.io',
}
export const MOCK_TOKEN = 'mock_token_2026'

interface AuthContextValue {
  user: typeof MOCK_USER | null
  token: string | null
  signIn: (email: string, password: string) => Promise<boolean>
  signOut: () => void
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: PropsWithChildren) {
  const [user, setUser] = useState<typeof MOCK_USER | null>(MOCK_USER)
  const [token, setToken] = useState<string | null>(MOCK_TOKEN)

  const value = useMemo<AuthContextValue>(
    () => ({
      user,
      token,
      async signIn(email, password) {
        await new Promise((resolve) => window.setTimeout(resolve, 500))
        if (email !== MOCK_USER.email || password !== MOCK_TOKEN) {
          toast.error('Invalid credentials')
          return false
        }
        setUser(MOCK_USER)
        setToken(MOCK_TOKEN)
        toast.success('Signed in successfully!')
        return true
      },
      signOut() {
        setUser(null)
        setToken(null)
        toast.success('Logged out')
      },
    }),
    [token, user],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const value = useContext(AuthContext)
  if (!value) throw new Error('useAuth must be used within AuthProvider.')
  return value
}
