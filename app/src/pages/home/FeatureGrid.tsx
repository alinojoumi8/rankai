import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import { Search, FileText, Zap, Smartphone, Link as LinkIcon, Users } from 'lucide-react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'

gsap.registerPlugin(ScrollTrigger)

const FEATURES = [
  {
    icon: Search,
    title: 'Deep Site Audit',
    description: 'Crawl every page, image, and link. Identify technical SEO issues invisible to the naked eye.',
    href: '/analyzer',
  },
  {
    icon: FileText,
    title: 'AI Content Score',
    description: 'Evaluate readability, keyword density, semantic relevance, and AI search readiness per page.',
    href: '/content',
  },
  {
    icon: Zap,
    title: 'Performance Lab',
    description: 'Measure Core Web Vitals, server response times, and render-blocking resources in real-time.',
    href: '/analyzer',
  },
  {
    icon: Smartphone,
    title: 'Mobile-First Check',
    description: 'Test responsive breakpoints, tap targets, viewport config, and mobile UX across devices.',
    href: '/analyzer',
  },
  {
    icon: LinkIcon,
    title: 'Backlink Health',
    description: 'Map your link profile, flag toxic domains, and benchmark against competitors.',
    href: '/backlinks',
  },
  {
    icon: Users,
    title: 'Competitor Intel',
    description: 'Analyze competitor sites side-by-side. Uncover their keyword gaps and content strategies.',
    href: '/analyzer',
  },
]

export default function FeatureGrid() {
  const sectionRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const el = sectionRef.current
    if (!el) return

    const ctx = gsap.context(() => {
      // Header animation
      const headerEls = el.querySelectorAll('.feature-header')
      gsap.fromTo(
        headerEls,
        { opacity: 0, y: 30 },
        {
          opacity: 1,
          y: 0,
          duration: 0.8,
          stagger: 0.1,
          ease: 'power3.out',
          scrollTrigger: {
            trigger: el,
            start: 'top 80%',
            toggleActions: 'play none none none',
          },
        }
      )

      // Cards animation
      const cards = el.querySelectorAll('.feature-card')
      gsap.fromTo(
        cards,
        { opacity: 0, y: 40 },
        {
          opacity: 1,
          y: 0,
          duration: 0.8,
          stagger: 0.1,
          ease: 'power3.out',
          scrollTrigger: {
            trigger: el.querySelector('.feature-grid'),
            start: 'top 85%',
            toggleActions: 'play none none none',
          },
        }
      )
    }, el)

    return () => ctx.revert()
  }, [])

  return (
    <section
      id="features"
      ref={sectionRef}
      className="w-full bg-bg-void py-20 md:py-[120px]"
    >
      <div className="section-container">
        {/* Section Header */}
        <div className="mb-16 max-w-2xl">
          <span className="feature-header eyebrow block mb-4">Capabilities</span>
          <h2 className="feature-header font-display text-[clamp(32px,4vw,56px)] font-semibold leading-[1.1] tracking-[-0.02em] text-text-primary mb-4">
            The AI Engine Behind Better Rankings
          </h2>
          <p className="feature-header font-body text-lg text-text-secondary leading-relaxed">
            Six specialized agents audit, analyze, and optimize every layer of your website.
          </p>
        </div>

        {/* Feature Grid */}
        <div className="feature-grid grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {FEATURES.map((feature) => {
            const Icon = feature.icon
            return (
              <Link
                key={feature.title}
                to={feature.href}
                className="feature-card group"
              >
                <div className="w-12 h-12 rounded-lg bg-[rgba(201,243,29,0.1)] flex items-center justify-center mb-6 group-hover:shadow-glow-lime transition-shadow duration-300">
                  <Icon size={24} className="text-accent-primary" />
                </div>
                <h3 className="font-display text-2xl font-medium text-text-primary mb-3 leading-tight">
                  {feature.title}
                </h3>
                <p className="font-body text-base text-text-secondary leading-relaxed">
                  {feature.description}
                </p>
              </Link>
            )
          })}
        </div>
      </div>
    </section>
  )
}
