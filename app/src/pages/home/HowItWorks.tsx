import { useEffect, useRef } from 'react'
import { Link } from 'react-router-dom'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'

gsap.registerPlugin(ScrollTrigger)

const STEPS = [
  {
    number: '01',
    title: 'Enter Your URL',
    description: 'Paste any website URL. No signup required for the first scan.',
  },
  {
    number: '02',
    title: 'AI Agents Analyze',
    description: 'Six parallel agents crawl, score, and benchmark your site against AI search criteria.',
  },
  {
    number: '03',
    title: 'Get Your Scorecard',
    description: 'A detailed breakdown of every issue, ranked by impact on AI search visibility.',
  },
  {
    number: '04',
    title: 'Fix with AI Guidance',
    description: 'Step-by-step recommendations, auto-generated meta descriptions, and content rewrites.',
  },
]

export default function HowItWorks() {
  const sectionRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const el = sectionRef.current
    if (!el) return

    const ctx = gsap.context(() => {
      // Left block fade in
      gsap.fromTo(
        el.querySelector('.hiw-left'),
        { opacity: 0, y: 40 },
        {
          opacity: 1,
          y: 0,
          duration: 1,
          ease: 'power3.out',
          scrollTrigger: {
            trigger: el,
            start: 'top 75%',
            toggleActions: 'play none none none',
          },
        }
      )

      // Right cards stagger in from right
      const cards = el.querySelectorAll('.hiw-step')
      gsap.fromTo(
        cards,
        { opacity: 0, x: 40 },
        {
          opacity: 1,
          x: 0,
          duration: 0.8,
          stagger: 0.15,
          ease: 'power3.out',
          scrollTrigger: {
            trigger: el.querySelector('.hiw-right'),
            start: 'top 80%',
            toggleActions: 'play none none none',
          },
        }
      )
    }, el)

    return () => ctx.revert()
  }, [])

  return (
    <section ref={sectionRef} className="w-full bg-bg-void py-20 md:py-[120px]">
      <div className="section-container">
        <div className="flex flex-col lg:flex-row gap-16 lg:gap-12">
          {/* Left Block - Sticky */}
          <div className="hiw-left lg:w-[45%] lg:sticky lg:top-[120px] lg:self-start">
            <span className="eyebrow block mb-4">How It Works</span>
            <h2 className="font-display text-[clamp(32px,4vw,56px)] font-semibold leading-[1.1] tracking-[-0.02em] text-text-primary mb-4">
              From URL to Action Plan in 60 Seconds
            </h2>
            <p className="font-body text-lg text-text-secondary leading-relaxed mb-8">
              Our AI agents work in parallel to deliver a complete audit faster than any human team.
            </p>
            <Link to="/analyzer" className="btn-primary inline-block">
              Start Your Free Scan <span className="ml-1">&rarr;</span>
            </Link>
          </div>

          {/* Right Block - 4 Steps */}
          <div className="hiw-right lg:w-[55%] flex flex-col gap-8">
            {STEPS.map((step) => (
              <div
                key={step.number}
                className="hiw-step bg-bg-surface border border-border-subtle rounded-2xl p-8 md:p-10 transition-all duration-300 hover:border-[rgba(201,243,29,0.2)]"
              >
                <span className="font-mono text-5xl font-bold text-accent-primary opacity-30 block mb-4">
                  {step.number}
                </span>
                <h3 className="font-display text-2xl font-medium text-text-primary mb-3">
                  {step.title}
                </h3>
                <p className="font-body text-base text-text-secondary leading-relaxed">
                  {step.description}
                </p>
              </div>
            ))}
          </div>
        </div>
      </div>
    </section>
  )
}
