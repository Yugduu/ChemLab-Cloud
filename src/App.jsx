import { lazy, Suspense, useEffect, useState } from 'react'
import { ArrowRight, ChevronRight, HardDrive, Menu, Moon, Search, Settings as SettingsIcon, Sun, X } from 'lucide-react'
import { Link, NavLink, Route, Routes, useLocation, useNavigate } from 'react-router-dom'
import { Dialog, Pending } from './components/ui'
import { pages } from './lib/navigation'
import { Dashboard } from './pages/Dashboard'
import { Settings } from './pages/Settings'

const Lab = lazy(() => import('./pages/Lab'))
const Molecules = lazy(() => import('./pages/Molecules'))
const Calculator = lazy(() => import('./pages/Calculator'))
const Reactions = lazy(() => import('./pages/Reactions'))
const Research = lazy(() => import('./pages/Research'))
const hosted = import.meta.env.VITE_HOSTED_WORKSPACE === 'true'

function Sidebar({ open, close }) {
  return <>
    {open && <button className="nav-overlay" type="button" aria-label="Close navigation" onClick={close} />}
    <aside id="sidebar" className={`sidebar ${open ? 'sidebar-open' : ''}`}>
      <Link className="brand" to="/" onClick={close}>
        <img src="/favicon.svg" width="38" height="38" alt="" />
        <span>ChemLab <strong>Cloud</strong><small>Virtual Chemistry Lab</small></span>
      </Link>
      <button className="icon-button mobile-close" type="button" aria-label="Close navigation" onClick={close}><X size={20} /></button>
      <nav className="sidebar-nav" aria-label="Main navigation">
        <span className="nav-label">Workspace</span>
        {pages.slice(0, 6).map(({ to, label, icon: Icon }) => <NavLink to={to} key={to} end={to === '/'} onClick={close}>
          <Icon size={19} strokeWidth={1.8} /><span>{label}</span>
        </NavLink>)}
        <div className="nav-divider" />
        <NavLink to="/settings" onClick={close}><SettingsIcon size={19} strokeWidth={1.8} /><span>Settings</span></NavLink>
      </nav>
      <div className="sidebar-footer"><HardDrive size={17} /><div><b>{hosted ? 'Research notebook' : 'Local workspace'}</b><small>{hosted ? 'Linked to this browser' : 'Stored on this device'}</small></div></div>
    </aside>
  </>
}

function SearchDialog({ onClose }) {
  const [query, setQuery] = useState('')
  const navigate = useNavigate()
  const matches = pages.filter((page) => `${page.label} ${page.description ?? ''}`.toLowerCase().includes(query.toLowerCase().trim()))
  return <Dialog label="Find a tool" onClose={onClose}>
    <form className="search-form" onSubmit={(event) => {
      event.preventDefault()
      if (matches.length) { navigate(matches[0].to); onClose() }
    }}>
      <Search size={18} /><input autoFocus type="search" placeholder="Search tools…" aria-label="Search tools" value={query} onChange={(event) => setQuery(event.target.value)} />
    </form>
    <div className="search-results">{matches.map(({ to, label, icon: Icon }) => <Link key={to} to={to} onClick={onClose}><Icon size={17} />{label}<ArrowRight size={15} /></Link>)}
      {!matches.length && <p className="muted">No tools match your search.</p>}
    </div>
  </Dialog>
}

export function App() {
  const [theme, setTheme] = useState(document.documentElement.dataset.theme || 'light')
  const [menuOpen, setMenuOpen] = useState(false)
  const [searchOpen, setSearchOpen] = useState(false)
  const { pathname } = useLocation()
  const page = pages.find((entry) => entry.to === pathname)

  useEffect(() => {
    if (!window.matchMedia) return
    const preference = matchMedia('(prefers-color-scheme: dark)')
    function update(event) {
      try { if (['light', 'dark'].includes(localStorage.getItem('chemlab-theme'))) return } catch { /* storage may be unavailable */ }
      setTheme(event.matches ? 'dark' : 'light')
    }
    preference.addEventListener('change', update)
    return () => preference.removeEventListener('change', update)
  }, [])

  useEffect(() => {
    document.documentElement.dataset.theme = theme
    document.querySelector('meta[name="theme-color"]').content = theme === 'dark' ? '#111a2b' : '#f5f7fb'
  }, [theme])

  useEffect(() => {
    window.scrollTo(0, 0)
    document.title = `${page?.label ?? 'Page not found'} | ChemLab Cloud`
  }, [pathname, page])

  useEffect(() => {
    function handleKey(event) {
      if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        setSearchOpen((open) => !open)
      }
      if (event.key === 'Escape') setMenuOpen(false)
    }
    window.addEventListener('keydown', handleKey)
    return () => window.removeEventListener('keydown', handleKey)
  }, [])

  function chooseTheme(value) {
    try { localStorage.setItem('chemlab-theme', value) } catch { /* theme still works in this session */ }
    setTheme(value)
  }

  const ThemeIcon = theme === 'dark' ? Moon : Sun
  const opposite = theme === 'dark' ? 'light' : 'dark'
  return <div className="app-shell">
    <a className="skip-link" href="#main-content">Skip to content</a>
    <Sidebar open={menuOpen} close={() => setMenuOpen(false)} />
    <div className="main-shell">
      <header className="topbar">
        <div className="breadcrumb">
          <button className="icon-button menu-button" type="button" aria-label="Open navigation" aria-controls="sidebar" aria-expanded={menuOpen} onClick={() => setMenuOpen(true)}><Menu size={22} /></button>
          <Link to="/">Workspace</Link><ChevronRight size={14} /><span>{page?.label ?? 'Page not found'}</span>
        </div>
        <div className="top-actions">
          <button className="search-trigger" type="button" aria-label="Search tools" onClick={() => setSearchOpen(true)}><Search size={17} /><span>Search tools…</span><kbd>Ctrl K</kbd></button>
          <button className="icon-button theme-toggle" type="button" aria-label={`Switch to ${opposite} mode`} title={`Switch to ${opposite} mode`} onClick={() => chooseTheme(opposite)}><ThemeIcon size={19} /></button>
        </div>
      </header>
      <main className="content" id="main-content">
        <Suspense fallback={<Pending />}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/lab" element={<Lab />} />
            <Route path="/molecules" element={<Molecules theme={theme} />} />
            <Route path="/calculator" element={<Calculator />} />
            <Route path="/reactions" element={<Reactions />} />
            <Route path="/research" element={<Research />} />
            <Route path="/settings" element={<Settings theme={theme} chooseTheme={chooseTheme} />} />
            <Route path="*" element={<section className="panel"><h1>Page not found</h1><Link className="text-link" to="/">Go to the dashboard <ArrowRight size={15} /></Link></section>} />
          </Routes>
        </Suspense>
      </main>
    </div>
    {searchOpen && <SearchDialog onClose={() => setSearchOpen(false)} />}
  </div>
}
