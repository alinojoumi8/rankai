import { useEffect, useRef, useState, memo } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'

gsap.registerPlugin(ScrollTrigger)

/* ───────── Animated counter hook ───────── */
function useCountUp(end: number, duration: number, start: boolean) {
  const [value, setValue] = useState(0)
  const rafRef = useRef<number>()
  const startTimeRef = useRef<number>()

  useEffect(() => {
    if (!start) return
    const animate = (timestamp: number) => {
      if (!startTimeRef.current) startTimeRef.current = timestamp
      const progress = Math.min((timestamp - startTimeRef.current) / (duration * 1000), 1)
      setValue(Math.floor(progress * end))
      if (progress < 1) {
        rafRef.current = requestAnimationFrame(animate)
      }
    }
    rafRef.current = requestAnimationFrame(animate)
    return () => { if (rafRef.current) cancelAnimationFrame(rafRef.current) }
  }, [start, end, duration])

  return value
}

/* ───────── Gauge Arc Component ───────── */
const GaugeArc = memo(function GaugeArc({
  percentage,
  color,
  delay = 0,
  started,
}: {
  percentage: number
  color: string
  delay?: number
  started: boolean
}) {
  const size = 80
  const strokeWidth = 6
  const radius = (size - strokeWidth) / 2
  const circumference = 2 * Math.PI * radius
  const dashOffset = circumference - (percentage / 100) * circumference
  const [animatedOffset, setAnimatedOffset] = useState(circumference)

  useEffect(() => {
    if (!started) return
    const timer = setTimeout(() => {
      setAnimatedOffset(dashOffset)
    }, delay * 1000)
    return () => clearTimeout(timer)
  }, [started, dashOffset, delay])

  return (
    <svg width={size} height={size / 2} viewBox={`0 0 ${size} ${size / 2}`} className="overflow-visible">
      {/* Background track - 4 segments */}
      {[0, 1, 2, 3].map((i) => (
        <path
          key={i}
          d={`M ${strokeWidth / 2 + i * (size / 4)} ${size / 2} A ${radius} ${radius} 0 0 1 ${strokeWidth / 2 + (i + 1) * (size / 4) - 2} ${size / 2}`}
          fill="none"
          stroke="rgba(255,255,255,0.1)"
          strokeWidth={strokeWidth}
          strokeLinecap="round"
        />
      ))}
      {/* Fill arc */}
      <path
        d={`M ${strokeWidth / 2} ${size / 2} A ${radius} ${radius} 0 0 1 ${size - strokeWidth / 2} ${size / 2}`}
        fill="none"
        stroke={color}
        strokeWidth={strokeWidth}
        strokeLinecap="round"
        strokeDasharray={circumference}
        strokeDashoffset={animatedOffset}
        style={{ transition: 'stroke-dashoffset 1.5s ease-out' }}
      />
    </svg>
  )
})

/* ───────── Score Card ───────── */
const ScoreCard = memo(function ScoreCard({
  label,
  score,
  grade,
  color,
  started,
  delay,
}: {
  label: string
  score: number
  grade: string
  color: string
  started: boolean
  delay: number
}) {
  const count = useCountUp(score, 2, started)

  return (
    <div className="flex flex-col items-center gap-3 p-4">
      <span className="font-mono text-xs uppercase tracking-[0.08em] text-text-tertiary">
        {label}
      </span>
      <div className="flex items-baseline gap-2">
        <span className="font-mono text-5xl font-bold" style={{ color }}>
          {count}
        </span>
        <span className="font-mono text-lg text-text-tertiary">/100</span>
      </div>
      <span className="font-mono text-sm font-medium" style={{ color }}>
        {grade}
      </span>
      <GaugeArc percentage={score} color={color} delay={delay} started={started} />
    </div>
  )
})

/* ───────── Main Component ───────── */
export default function LiveScorePreview() {
  const sectionRef = useRef<HTMLDivElement>(null)
  const [started, setStarted] = useState(false)

  useEffect(() => {
    const el = sectionRef.current
    if (!el) return

    const ctx = gsap.context(() => {
      gsap.fromTo(
        el.querySelectorAll('.lsp-animate'),
        { opacity: 0, y: 30 },
        {
          opacity: 1,
          y: 0,
          duration: 0.8,
          stagger: 0.1,
          ease: 'power3.out',
          scrollTrigger: {
            trigger: el,
            start: 'top 75%',
            toggleActions: 'play none none none',
            onEnter: () => setStarted(true),
          },
        }
      )
    }, el)

    return () => ctx.revert()
  }, [])

  const scores = [
    { label: 'Overall Score', score: 78, grade: 'B+', color: '#FACC15' },
    { label: 'SEO Health', score: 92, grade: 'A', color: '#4ADE80' },
    { label: 'Performance', score: 65, grade: 'C+', color: '#FACC15' },
    { label: 'Content', score: 81, grade: 'B+', color: '#4ADE80' },
  ]

  return (
    <section ref={sectionRef} className="w-full bg-bg-surface py-20 md:py-[120px]">
      <div className="section-container max-w-[1000px]">
        {/* Section Header */}
        <div className="text-center mb-12">
          <span className="lsp-animate eyebrow block mb-4">Live Preview</span>
          <h2 className="lsp-animate font-display text-[clamp(32px,4vw,56px)] font-semibold leading-[1.1] tracking-[-0.02em] text-text-primary mb-4">
            See What the AI Sees
          </h2>
          <p className="lsp-animate font-body text-lg text-text-secondary leading-relaxed">
            A real-time preview of the scorecard you'll receive after scanning your site.
          </p>
        </div>

        {/* Scorecard Preview */}
        <div className="lsp-animate bg-bg-void rounded-2xl p-6 md:p-12 border border-border-subtle max-w-[800px] mx-auto">
          {/* Top bar */}
          <div className="flex items-center justify-between mb-8 pb-4 border-b border-border-subtle">
            <span className="font-mono text-xs text-text-tertiary">
              rankai.io/analyzer
            </span>
            <span className="status-badge-live">
              <span className="w-2 h-2 rounded-full bg-status-success animate-pulse-live inline-block" />
              LIVE
            </span>
          </div>

          {/* Score Cards */}
          <div className="grid grid-cols-2 lg:grid-cols-4 gap-4 mb-8">
            {scores.map((s, i) => (
              <ScoreCard
                key={s.label}
                {...s}
                started={started}
                delay={i * 0.2}
              />
            ))}
          </div>

          {/* Bottom row */}
          <div className="flex flex-col sm:flex-row items-center justify-center gap-4 sm:gap-8 pt-6 border-t border-border-subtle">
            <span className="font-mono text-sm text-status-error">
              12 Critical Issues Found
            </span>
            <span className="hidden sm:block w-px h-4 bg-border-subtle" />
            <span className="font-mono text-sm text-status-warning">
              8 Optimization Opportunities
            </span>
          </div>
        </div>
      </div>
    </section>
  )
}
