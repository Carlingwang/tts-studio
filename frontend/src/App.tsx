import { HashRouter, Routes, Route, NavLink } from 'react-router-dom'
import QuickMode from './pages/QuickMode'
import History from './pages/History'
import Settings from './pages/Settings'

function Layout({ children }: { children: React.ReactNode }) {
  return (
    <div className="min-h-screen bg-bg-primary text-text-primary">
      <nav className="border-b border-border bg-bg-secondary">
        <div className="max-w-3xl mx-auto px-6 flex items-center gap-8 h-12">
          <span className="font-display text-lg font-bold">TTS Studio</span>
          <div className="flex gap-1">
            {[
              { to: '/', label: '合成' },
              { to: '/history', label: '历史' },
              { to: '/settings', label: '设置' },
            ].map(({ to, label }) => (
              <NavLink
                key={to}
                to={to}
                end={to === '/'}
                className={({ isActive }) =>
                  `px-3 py-1.5 text-sm rounded-md transition-colors ${
                    isActive
                      ? 'text-accent font-medium'
                      : 'text-text-secondary hover:text-text-primary'
                  }`
                }
              >
                {label}
              </NavLink>
            ))}
          </div>
        </div>
      </nav>
      <main>{children}</main>
    </div>
  )
}

export default function App() {
  return (
    <HashRouter>
      <Layout>
        <Routes>
          <Route path="/" element={<QuickMode />} />
          <Route path="/history" element={<History />} />
          <Route path="/settings" element={<Settings />} />
        </Routes>
      </Layout>
    </HashRouter>
  )
}
