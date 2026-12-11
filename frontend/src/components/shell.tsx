import { NavLink, useNavigate } from 'react-router-dom'
import {
  FiClock,
  FiGrid,
  FiLogOut,
  FiMoon,
  FiShield,
  FiSun,
  FiUploadCloud,
  FiUser,
} from 'react-icons/fi'
import { useAuth } from '../context/AuthContext'
import { useTheme } from '../context/ThemeContext'
import { Button } from './ui'

export function Navbar() {
  const { user, signOut } = useAuth()
  const { isDark, toggleTheme } = useTheme()
  const navigate = useNavigate()

  return (
    <header className="sticky top-0 z-30 border-b border-slate-200/70 bg-white/80 backdrop-blur-xl dark:border-slate-800 dark:bg-slate-950/75">
      <div className="mx-auto flex h-16 max-w-7xl items-center justify-between px-4 sm:px-6">
        <NavLink to="/" className="flex items-center gap-2 text-lg font-extrabold tracking-tight">
          <span className="grid size-9 place-items-center rounded-xl bg-indigo-600 text-white">
            <FiShield />
          </span>
          <span>LexiShield AI</span>
        </NavLink>
        <div className="flex items-center gap-2">
          <Button
            variant="ghost"
            size="sm"
            aria-label="Toggle color theme"
            aria-pressed={isDark}
            title={isDark ? 'Switch to day theme' : 'Switch to night theme'}
            onClick={toggleTheme}
          >
            {isDark ? <FiSun /> : <FiMoon />}
          </Button>
          {user ? (
            <>
              <span className="hidden text-sm font-medium sm:block">{user.name}</span>
              <Button
                variant="outline"
                size="sm"
                onClick={() => {
                  signOut()
                  navigate('/login')
                }}
              >
                <FiLogOut />
                Logout
              </Button>
            </>
          ) : (
            <Button size="sm" onClick={() => navigate('/login')}>
              Sign In
            </Button>
          )}
        </div>
      </div>
    </header>
  )
}

const navigation = [
  { to: '/dashboard', label: 'Dashboard', icon: FiGrid },
  { to: '/upload', label: 'Upload Contract', icon: FiUploadCloud },
  { to: '/history', label: 'History', icon: FiClock },
  { to: '/profile', label: 'Profile', icon: FiUser },
]

export function Sidebar() {
  return (
    <aside className="hidden w-64 shrink-0 lg:block">
      <nav className="sticky top-20 space-y-1 rounded-2xl border border-slate-200/80 bg-white/70 p-3 dark:border-slate-800 dark:bg-slate-900/50">
        {navigation.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 rounded-xl px-3 py-2.5 text-sm font-medium transition ${
                isActive
                  ? 'bg-indigo-50 text-indigo-700 dark:bg-indigo-950/70 dark:text-indigo-300'
                  : 'text-slate-600 hover:bg-slate-100 dark:text-slate-300 dark:hover:bg-slate-800'
              }`
            }
          >
            <Icon className="text-base" />
            {label}
          </NavLink>
        ))}
      </nav>
    </aside>
  )
}

export function Footer() {
  return (
    <footer className="mt-auto py-6 text-center text-xs text-slate-400">
      © 2026 LexiShield AI • Final Year Project Demo
    </footer>
  )
}
