import { lazy, Suspense } from 'react'

/* ───────── lazy GSAP components (scroll-driven) ───────── */
const HeroSection = lazy(() => import('./home/HeroSection'))
const TrustBar = lazy(() => import('./home/TrustBar'))
const FeatureGrid = lazy(() => import('./home/FeatureGrid'))
const HowItWorks = lazy(() => import('./home/HowItWorks'))
const LiveScorePreview = lazy(() => import('./home/LiveScorePreview'))

/* ───────── loading fallback ───────── */
function SectionFallback({ className = '' }: { className?: string }) {
  return <div className={className} style={{ minHeight: '50vh' }} />
}

/* ───────── Home page ───────── */
export default function Home() {
  return (
    <div>
      <Suspense fallback={<SectionFallback className="min-h-[100dvh]" />}>
        <HeroSection />
      </Suspense>

      <Suspense fallback={<SectionFallback />}>
        <TrustBar />
      </Suspense>

      <Suspense fallback={<SectionFallback />}>
        <FeatureGrid />
      </Suspense>

      <Suspense fallback={<SectionFallback />}>
        <HowItWorks />
      </Suspense>

      <Suspense fallback={<SectionFallback />}>
        <LiveScorePreview />
      </Suspense>
    </div>
  )
}
