import { useState, useEffect } from 'react'
import { Link, useLocation } from 'react-router-dom'
import { Menu, X } from 'lucide-react'

const NAV_LINKS = [
  { label: 'Analyzer', href: '/analyzer' },
  { label: 'Features', href: '/#features' },
  { label: 'Content', href: '/content' },
  { label: 'Backlinks', href: '/backlinks' },
  { label: 'Pricing', href: '/pricing' },
]

export default function Navbar() {
  const [scrolled, setScrolled] = useState(false)
  const [mobileOpen, setMobileOpen] = useState(false)
  const location = useLocation()

  useEffect(() => {
    const onScroll = () => setScrolled(window.scrollY > 100)
    window.addEventListener('scroll', onScroll, { passive: true })
    return () => window.removeEventListener('scroll', onScroll)
  }, [])

  useEffect(() => {
    setMobileOpen(false)
  }, [location.pathname])

  const isHome = location.pathname === '/'

  const handleAnchor = (href: string) => {
    if (href.startsWith('/#') && isHome) {
      const id = href.replace('/#', '')
      const el = document.getElementById(id)
      if (el) el.scrollIntoView({ behavior: 'smooth' })
    }
    setMobileOpen(false)
  }

  return (
    <>
      <nav
        className="fixed top-0 left-0 right-0 z-50 h-16 flex items-center transition-all duration-300"
        style={{
          background: scrolled ? 'rgba(10,10,10,0.8)' : 'transparent',
          backdropFilter: scrolled ? 'blur(12px)' : 'none',
        }}
      >
        <div className="section-container w-full flex items-center justify-between">
          {/* Logo */}
          <Link to="/" className="flex items-center gap-0 font-display text-xl font-bold text-text-primary tracking-tight">
            <span>Rank</span>
            <span className="text-accent-primary">AI</span>
            <span className="ml-1 w-2 h-2 rounded-full bg-accent-primary inline-block" />
          </Link>

          {/* Desktop Links */}
          <div className="hidden lg:flex items-center gap-8">
            {NAV_LINKS.map((link) =>
              link.href.startsWith('/#') ? (
                <Link
                  key={link.label}
                  to={isHome ? '/' : link.href}
                  onClick={() => handleAnchor(link.href)}
                  className="relative font-body font-medium text-sm uppercase tracking-[0.06em] text-text-secondary hover:text-text-primary transition-colors duration-200 group"
                >
                  {link.label}
                  <span className="absolute bottom-0 left-0 w-full h-px bg-accent-primary transform scale-x-0 group-hover:scale-x-100 transition-transform duration-300 origin-left" />
                </Link>
              ) : (
                <Link
                  key={link.label}
                  to={link.href}
                  className="relative font-body font-medium text-sm uppercase tracking-[0.06em] text-text-secondary hover:text-text-primary transition-colors duration-200 group"
                >
                  {link.label}
                  <span className="absolute bottom-0 left-0 w-full h-px bg-accent-primary transform scale-x-0 group-hover:scale-x-100 transition-transform duration-300 origin-left" />
                </Link>
              )
            )}
          </div>

          {/* CTA */}
          <div className="hidden lg:block">
            <Link to="/analyzer" className="btn-primary text-xs py-3 px-6">
              Scan My Site <span className="ml-1">&rarr;</span>
            </Link>
          </div>

          {/* Mobile Hamburger */}
          <button
            className="lg:hidden text-text-primary p-2"
            onClick={() => setMobileOpen(!mobileOpen)}
            aria-label="Toggle menu"
          >
            {mobileOpen ? <X size={24} /> : <Menu size={24} />}
          </button>
        </div>
      </nav>

      {/* Mobile Menu Overlay */}
      {mobileOpen && (
        <div className="fixed inset-0 z-40 bg-bg-void flex flex-col items-center justify-center gap-8">
          {NAV_LINKS.map((link) =>
            link.href.startsWith('/#') ? (
              <Link
                key={link.label}
                to={isHome ? '/' : link.href}
                onClick={() => handleAnchor(link.href)}
                className="font-display text-2xl font-medium text-text-primary hover:text-accent-primary transition-colors duration-200"
              >
                {link.label}
              </Link>
            ) : (
              <Link
                key={link.label}
                to={link.href}
                className="font-display text-2xl font-medium text-text-primary hover:text-accent-primary transition-colors duration-200"
              >
                {link.label}
              </Link>
            )
          )}
          <Link to="/analyzer" className="btn-primary mt-4">
            Scan My Site <span className="ml-1">&rarr;</span>
          </Link>
        </div>
      )}
    </>
  )
}
