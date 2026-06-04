import { Link } from 'react-router-dom'
import { Github, Twitter, Linkedin } from 'lucide-react'

const productLinks = [
  { label: 'Analyzer', href: '/analyzer' },
  { label: 'Content Engine', href: '/content' },
  { label: 'Backlinks', href: '/backlinks' },
  { label: 'Pricing', href: '/pricing' },
]

const resourceLinks = [
  { label: 'Documentation', href: '#' },
  { label: 'API Reference', href: '#' },
  { label: 'Blog', href: '#' },
  { label: 'Changelog', href: '#' },
]

const companyLinks = [
  { label: 'About', href: '/about' },
  { label: 'Careers', href: '#' },
  { label: 'Contact', href: '#' },
  { label: 'Legal', href: '#' },
]

export default function Footer() {
  return (
    <footer className="w-full bg-bg-void border-t border-border-subtle">
      <div className="section-container py-16 pb-10">
        {/* Top Row */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-12 mb-16">
          {/* Col 1: Logo + Tagline */}
          <div>
            <Link to="/" className="flex items-center gap-0 font-display text-xl font-bold text-text-primary tracking-tight mb-4">
              <span>Rank</span>
              <span className="text-accent-primary">AI</span>
              <span className="ml-1 w-2 h-2 rounded-full bg-accent-primary inline-block" />
            </Link>
            <p className="font-body text-base text-text-secondary leading-relaxed">
              AI-Powered Website Intelligence
            </p>
          </div>

          {/* Col 2: Product */}
          <div>
            <h4 className="font-mono text-xs uppercase tracking-[0.08em] text-text-tertiary mb-4">
              Product
            </h4>
            <ul className="space-y-3">
              {productLinks.map((link) => (
                <li key={link.label}>
                  <Link
                    to={link.href}
                    className="font-body text-sm text-text-secondary hover:text-accent-primary transition-colors duration-200"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Col 3: Resources */}
          <div>
            <h4 className="font-mono text-xs uppercase tracking-[0.08em] text-text-tertiary mb-4">
              Resources
            </h4>
            <ul className="space-y-3">
              {resourceLinks.map((link) => (
                <li key={link.label}>
                  <Link
                    to={link.href}
                    className="font-body text-sm text-text-secondary hover:text-accent-primary transition-colors duration-200"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>

          {/* Col 4: Company */}
          <div>
            <h4 className="font-mono text-xs uppercase tracking-[0.08em] text-text-tertiary mb-4">
              Company
            </h4>
            <ul className="space-y-3">
              {companyLinks.map((link) => (
                <li key={link.label}>
                  <Link
                    to={link.href}
                    className="font-body text-sm text-text-secondary hover:text-accent-primary transition-colors duration-200"
                  >
                    {link.label}
                  </Link>
                </li>
              ))}
            </ul>
          </div>
        </div>

        {/* Bottom Row */}
        <div className="flex flex-col sm:flex-row items-center justify-between gap-4 pt-8 border-t border-border-subtle">
          <p className="font-mono text-xs text-text-tertiary">
            &copy; 2025 RankAI. All rights reserved.
          </p>
          <div className="flex items-center gap-4">
            <Link to="#" className="text-text-tertiary hover:text-accent-primary transition-colors duration-200">
              <Github size={20} />
            </Link>
            <Link to="#" className="text-text-tertiary hover:text-accent-primary transition-colors duration-200">
              <Twitter size={20} />
            </Link>
            <Link to="#" className="text-text-tertiary hover:text-accent-primary transition-colors duration-200">
              <Linkedin size={20} />
            </Link>
          </div>
        </div>
      </div>
    </footer>
  )
}
