import { useEffect, useRef, memo } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'

gsap.registerPlugin(ScrollTrigger)

/* ───────── HUD Ring SVG ───────── */
const HUDRing = memo(function HUDRing({
  size,
  strokeColor,
  strokeWidth = 2,
  dashArray,
  className = '',
  style = {},
}: {
  size: number
  strokeColor: string
  strokeWidth?: number
  dashArray?: string
  className?: string
  style?: React.CSSProperties
}) {
  const r = (size - strokeWidth) / 2
  return (
    <svg
      width={size}
      height={size}
      viewBox={`0 0 ${size} ${size}`}
      className={className}
      style={{ transform: 'rotate(-90deg)', ...style }}
    >
      <circle
        cx={size / 2}
        cy={size / 2}
        r={r}
        fill="none"
        stroke={strokeColor}
        strokeWidth={strokeWidth}
        strokeDasharray={dashArray || `${2 * Math.PI * r * 0.25} ${2 * Math.PI * r * 0.75}`}
        strokeLinecap="round"
        style={{ opacity: 0.8 }}
      />
    </svg>
  )
})

/* ───────── Grid Box ───────── */
const GridBox = memo(function GridBox({ delay = 0 }: { delay?: number }) {
  return (
    <div
      className="border border-[rgba(255,255,255,0.2)] bg-black"
      style={{
        width: 60,
        height: 40,
        animation: `fadeScaleIn 0.4s ease-out ${delay}s both`,
      }}
    />
  )
})

/* ───────── Hero Section ───────── */
export default function HeroSection() {
  const sectionRef = useRef<HTMLDivElement>(null)
  const pinRef = useRef<HTMLDivElement>(null)
  const imageRef = useRef<HTMLDivElement>(null)
  const hudRef = useRef<HTMLDivElement>(null)
  const ringsRef = useRef<HTMLDivElement>(null)
  const leftGridRef = useRef<HTMLDivElement>(null)
  const centerGridRef = useRef<HTMLDivElement>(null)
  const rightGridRef = useRef<HTMLDivElement>(null)
  const lineRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    const section = sectionRef.current
    const pinWrap = pinRef.current
    if (!section || !pinWrap) return

    const ctx = gsap.context(() => {
      /* ── Pin the hero for 150vh scroll ── */
      const tl = gsap.timeline({
        scrollTrigger: {
          trigger: section,
          start: 'top top',
          end: '+=150%',
          pin: pinWrap,
          scrub: 0.8,
          onLeaveBack: () => {
            // Reset all elements when scrolling back to top
            gsap.set(imageRef.current, { opacity: 1, scale: 1 })
            gsap.set(ringsRef.current, { opacity: 1, scale: 1 })
            gsap.set(hudRef.current, { opacity: 1 })
          },
        },
      })

      /* 0-10%: Image fades in, rings begin */
      tl.fromTo(
        imageRef.current,
        { opacity: 0, scale: 1.05 },
        { opacity: 1, scale: 1, ease: 'none' },
        0
      )

      /* 10-25%: Left cyan ring + left grid */
      tl.fromTo(
        leftGridRef.current,
        { opacity: 0, scale: 0.8 },
        { opacity: 1, scale: 1, ease: 'power2.out' },
        0.12
      )

      /* 20-35%: Center ring + center grid */
      tl.fromTo(
        centerGridRef.current,
        { opacity: 0, scale: 0.8 },
        { opacity: 1, scale: 1, ease: 'power2.out' },
        0.2
      )

      /* 25%: Measurement line sweep */
      tl.fromTo(
        lineRef.current,
        { x: '-100%', opacity: 0 },
        { x: '150%', opacity: 1, ease: 'power2.inOut' },
        0.22
      )

      /* 35-50%: Right lime ring + right grid */
      tl.fromTo(
        rightGridRef.current,
        { opacity: 0, scale: 0.8 },
        { opacity: 1, scale: 1, ease: 'power2.out' },
        0.32
      )

      /* 65-100%: Everything fades, image scales down */
      tl.to(
        hudRef.current,
        { opacity: 0, ease: 'power2.in' },
        0.6
      )
      tl.to(
        ringsRef.current,
        { opacity: 0, scale: 0.9, ease: 'power2.in' },
        0.65
      )
      tl.to(
        imageRef.current,
        { scale: 0.95, opacity: 0.6, ease: 'power2.in' },
        0.7
      )
    }, section)

    return () => ctx.revert()
  }, [])

  return (
    <section ref={sectionRef} className="relative" style={{ height: '250vh' }}>
      <div ref={pinRef} className="relative w-full min-h-[100dvh] overflow-hidden">
        {/* Background architectural image */}
        <div
          ref={imageRef}
          className="absolute inset-0 z-[1]"
          style={{ opacity: 0 }}
        >
          <img
            src="/hero-scan.jpg"
            alt="AI scan visualization"
            className="w-full h-full object-cover"
            style={{ filter: 'grayscale(100%) contrast(1.2)' }}
          />
          <div className="absolute inset-0 bg-[rgba(10,10,10,0.3)]" />
        </div>

        {/* HUD Overlay */}
        <div ref={hudRef} className="absolute inset-0 z-[2] flex items-center justify-center" style={{ opacity: 0 }}>
          {/* Center Logo & Metadata */}
          <div className="absolute top-[15%] left-1/2 -translate-x-1/2 text-center z-[5]">
            <h1 className="font-display text-5xl md:text-6xl font-light text-text-primary tracking-tight mb-3">
              RankAI
            </h1>
            <span className="font-mono text-xs tracking-[0.12em] text-text-tertiary uppercase">
              AI-Powered Website Audit Engine
            </span>
          </div>

          {/* HUD Rings */}
          <div ref={ringsRef} className="absolute inset-0 flex items-center justify-center pointer-events-none">
            {/* Left ring - cyan */}
            <div className="absolute hidden lg:block" style={{ left: '20%', top: '50%', transform: 'translateY(-50%)' }}>
              <HUDRing size={280} strokeColor="#00D4FF" className="hud-ring-glow" />
            </div>

            {/* Center ring - gradient */}
            <div className="absolute" style={{ left: '50%', top: '50%', transform: 'translate(-50%, -50%)' }}>
              <div className="relative">
                <svg width={400} height={400} viewBox="0 0 400 400" className="hud-ring-glow" style={{ transform: 'rotate(-90deg)' }}>
                  <defs>
                    <linearGradient id="ringGradient" x1="0%" y1="0%" x2="100%" y2="0%">
                      <stop offset="0%" stopColor="#00D4FF" />
                      <stop offset="100%" stopColor="#C9F31D" />
                    </linearGradient>
                  </defs>
                  <circle
                    cx="200"
                    cy="200"
                    r="198"
                    fill="none"
                    stroke="url(#ringGradient)"
                    strokeWidth={2}
                    strokeDasharray={`${2 * Math.PI * 198 * 0.3} ${2 * Math.PI * 198 * 0.7}`}
                    strokeLinecap="round"
                    style={{ opacity: 0.8 }}
                  />
                </svg>
              </div>
            </div>

            {/* Right ring - lime */}
            <div className="absolute hidden lg:block" style={{ right: '20%', top: '50%', transform: 'translateY(-50%)' }}>
              <HUDRing size={280} strokeColor="#C9F31D" className="hud-ring-glow" />
            </div>
          </div>

          {/* Grid Boxes */}
          {/* Left Grid - 2x2 */}
          <div
            ref={leftGridRef}
            className="absolute z-[4] hidden lg:grid"
            style={{
              left: '15%',
              top: '45%',
              gridTemplateColumns: 'repeat(2, 1fr)',
              gap: 8,
              opacity: 0,
            }}
          >
            <GridBox delay={0} />
            <GridBox delay={0.05} />
            <GridBox delay={0.1} />
            <GridBox delay={0.15} />
            <div className="col-span-2 mt-2">
              <span className="hud-text-box font-display text-sm font-light">SEO</span>
            </div>
          </div>

          {/* Center Grid - 3 vertical boxes */}
          <div
            ref={centerGridRef}
            className="absolute z-[4] flex flex-col gap-2"
            style={{
              left: '50%',
              top: '60%',
              transform: 'translateX(-50%)',
              opacity: 0,
            }}
          >
            <div className="flex gap-2">
              <div className="border border-[rgba(255,255,255,0.2)] bg-black" style={{ width: 80, height: 120 }} />
              <div className="border border-[rgba(255,255,255,0.2)] bg-black" style={{ width: 80, height: 120 }} />
              <div className="border border-[rgba(255,255,255,0.2)] bg-black" style={{ width: 80, height: 120 }} />
            </div>
            <div className="flex gap-3 mt-2 justify-center">
              <span className="hud-text-box font-display text-sm font-light">PERFORMANCE</span>
              <span className="hud-text-box font-display text-sm font-light">MOBILE</span>
            </div>
          </div>

          {/* Right Grid - 2x2 */}
          <div
            ref={rightGridRef}
            className="absolute z-[4] hidden lg:grid"
            style={{
              right: '15%',
              top: '45%',
              gridTemplateColumns: 'repeat(2, 1fr)',
              gap: 8,
              opacity: 0,
            }}
          >
            <GridBox delay={0} />
            <GridBox delay={0.05} />
            <GridBox delay={0.1} />
            <GridBox delay={0.15} />
            <div className="col-span-2 mt-2 text-right">
              <span className="hud-text-box font-display text-sm font-light">ACCESSIBILITY</span>
            </div>
          </div>

          {/* Measurement Line */}
          <div
            ref={lineRef}
            className="absolute z-[3] h-0.5 bg-accent-primary"
            style={{
              width: '60%',
              top: '55%',
              left: '20%',
              opacity: 0,
              boxShadow: '0 0 10px rgba(201,243,29,0.5)',
            }}
          >
            {/* Tick marks */}
            <div className="absolute -top-1 left-0 w-px h-3 bg-accent-primary" />
            <div className="absolute -top-1 left-1/4 w-px h-3 bg-accent-primary" />
            <div className="absolute -top-1 left-1/2 w-px h-3 bg-accent-primary" />
            <div className="absolute -top-1 left-3/4 w-px h-3 bg-accent-primary" />
            <div className="absolute -top-1 right-0 w-px h-3 bg-accent-primary" />
          </div>

          {/* Floating corner brackets */}
          <div className="absolute top-8 left-8 w-8 h-8 border-l border-t border-[rgba(255,255,255,0.3)] z-[5]" />
          <div className="absolute top-8 right-8 w-8 h-8 border-r border-t border-[rgba(255,255,255,0.3)] z-[5]" />
          <div className="absolute bottom-8 left-8 w-8 h-8 border-l border-b border-[rgba(255,255,255,0.3)] z-[5]" />
          <div className="absolute bottom-8 right-8 w-8 h-8 border-r border-b border-[rgba(255,255,255,0.3)] z-[5]" />
        </div>

        {/* Scroll hint */}
        <div className="absolute bottom-8 left-1/2 -translate-x-1/2 z-[6] flex flex-col items-center gap-2">
          <span className="font-mono text-xs text-text-tertiary uppercase tracking-widest">Scroll</span>
          <div className="w-px h-8 bg-gradient-to-b from-accent-primary to-transparent animate-pulse" />
        </div>
      </div>

      <style>{`
        @keyframes fadeScaleIn {
          from { opacity: 0; transform: scale(0); }
          to { opacity: 1; transform: scale(1); }
        }
      `}</style>
    </section>
  )
}
