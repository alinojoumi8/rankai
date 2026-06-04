import { useEffect, useRef } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'

gsap.registerPlugin(ScrollTrigger)

const PARTNERS = ['Stripe', 'Vercel', 'Notion', 'Linear', 'Figma', 'Discord']

export default function TrustBar() {
  const ref = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const el = ref.current
    if (!el) return

    const ctx = gsap.context(() => {
      const items = el.querySelectorAll('.partner-logo')
      gsap.fromTo(
        items,
        { opacity: 0, y: 20 },
        {
          opacity: 0.4,
          y: 0,
          duration: 0.6,
          stagger: 0.08,
          ease: 'power3.out',
          scrollTrigger: {
            trigger: el,
            start: 'top 85%',
            toggleActions: 'play none none none',
          },
        }
      )
    }, el)

    return () => ctx.revert()
  }, [])

  return (
    <div ref={ref} className="w-full bg-bg-surface py-6">
      <div className="section-container flex flex-wrap items-center justify-center gap-8 md:gap-12">
        {PARTNERS.map((name) => (
          <span
            key={name}
            className="partner-logo font-body font-medium text-base uppercase tracking-wider text-text-tertiary transition-opacity duration-300 hover:opacity-80 cursor-default"
            style={{ opacity: 0.4 }}
          >
            {name}
          </span>
        ))}
      </div>
    </div>
  )
}
