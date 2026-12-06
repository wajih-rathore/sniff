import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Pause, Play } from 'lucide-react'
import { cn } from 'cn'
import { useParallax } from '@/motion'
import overview from '@/assets/shots/overview.webp'
import review from '@/assets/shots/review.webp'
import settingsAi from '@/assets/shots/settings-ai.webp'
import addFolder from '@/assets/shots/add-folder.webp'
import openWebm from '@/assets/clips/open.webm'
import openMp4 from '@/assets/clips/open.mp4'
import openPoster from '@/assets/clips/open.webp'
import findWebm from '@/assets/clips/find.webm'
import findMp4 from '@/assets/clips/find.mp4'
import findPoster from '@/assets/clips/find.webp'
import searchWebm from '@/assets/clips/search.webm'
import searchMp4 from '@/assets/clips/search.mp4'
import searchPoster from '@/assets/clips/search.webp'
import askWebm from '@/assets/clips/ask.webm'
import askMp4 from '@/assets/clips/ask.mp4'
import askPoster from '@/assets/clips/ask.webp'
import totalWebm from '@/assets/clips/total.webm'
import totalMp4 from '@/assets/clips/total.mp4'
import totalPoster from '@/assets/clips/total.webp'
import reviewWebm from '@/assets/clips/review.webm'
import reviewMp4 from '@/assets/clips/review.mp4'
import reviewPoster from '@/assets/clips/review.webp'

// Screenshots of the app in mock mode (fictional demo data), taken at 2x; width and height are the 1x size.
export const shots = {
  overview: { src: overview, width: 880, height: 390 },
  review: { src: review, width: 880, height: 346 },
  settingsAi: { src: settingsAi, width: 880, height: 252 },
  addFolder: { src: addFolder, width: 880, height: 252 },
}

// Screen recordings of the same demo, at 2x. Each already shows the window on Sniff's blue desk; the webp is the poster,
// one still from the clip, and `still` says what that still shows (the alt text with reduced motion).
export const clips = {
  open: { webm: openWebm, mp4: openMp4, poster: openPoster, width: 928, height: 392,
    still: 'Sniff with passport typed in: Alex Morgan, passport is the first result, and the preview shows its page, from a phone photo named IMG_2231.jpg.' },
  find: { webm: findWebm, mp4: findMp4, poster: findPoster, width: 928, height: 530,
    still: 'Sniff with find the Q2 report from last year typed in: Q2 2025 sales report.pdf is the first result, above the 2026 report, and the preview shows its first page.' },
  search: { webm: searchWebm, mp4: searchMp4, poster: searchPoster, width: 928, height: 346,
    still: "Sniff with laptop typed in: the Northwind Electronics receipt, the Northwind warranty card and the Harbor Insurance policy, with the receipt's laptop line highlighted in the preview." },
  ask: { webm: askWebm, mp4: askMp4, poster: askPoster, width: 928, height: 304,
    still: "Sniff answering when does my passport expire: 15 Mar 2029, in 830 days, from Alex Morgan's passport, page 1." },
  total: { webm: totalWebm, mp4: totalMp4, poster: totalPoster, width: 928, height: 576,
    still: 'Sniff answering how much did I spend on electricity this year: $1,297.30 or $1,306.30, because two files disagree on the Brightline Energy bill for Nov 2026.' },
  review: { webm: reviewWebm, mp4: reviewMp4, poster: reviewPoster, width: 928, height: 402,
    still: 'The Review screen in Sniff: a Brightline Energy bill for Nov 2026 with $123.64 highlighted and marked Needs review, next to Accept, Correct and Skip.' },
}

type ShotProps = { shot: (typeof shots)[keyof typeof shots]; alt: string; eager?: boolean; className?: string }
type VideoProps = { clip: (typeof clips)[keyof typeof clips]; alt: string; playing?: boolean }

/** A screenshot of the Sniff window. The frame clips the window's own rounded corners. */
export function Shot({ shot, alt, eager, className }: ShotProps) {
  return (
    <img
      src={shot.src}
      width={shot.width}
      height={shot.height}
      alt={alt}
      loading={eager ? 'eager' : 'lazy'}
      fetchPriority={eager ? 'high' : undefined}
      decoding="async"
      className={cn('block h-auto max-w-full', className)}
    />
  )
}

export type Tone = 'blue' | 'indigo' | 'sand' | 'sage'

type FrameProps = ShotProps & {
  /** The backdrop colour. blue is Sniff's own desktop; use it unless a section needs to read apart. */
  tone?: Tone
  /** Optional: a short label in the top-left corner, e.g. <><Search /> Search</>. */
  label?: ReactNode
  /** Let the window rise into place on scroll (default). Turn off above the fold. */
  rise?: boolean
}

/**
 * How every screenshot sits on the page: the Sniff window on a coloured desk, the one patch of colour on the light page.
 * The window sits 48 px (phones 24) from the top and sides, and runs into the bottom edge.
 */
export function Frame({ tone = 'blue', label, rise = true, className, ...shot }: FrameProps) {
  const win = useRef<HTMLDivElement>(null)
  useParallax(win, { amount: rise ? 48 : 0 })
  return (
    <figure className={cn('relative overflow-hidden rounded-2xl px-6 pt-10 sm:px-12 sm:pt-14', className)} style={{ background: `var(--tone-${tone})` }}>
      {label && (
        <figcaption className="absolute top-3 left-3 inline-flex h-7 items-center gap-1.5 rounded-md bg-card px-2.5 text-xs font-medium text-foreground shadow-raised [&_svg]:size-3.5">
          {label}
        </figcaption>
      )}
      <div ref={win} className="overflow-hidden rounded-t-[10px] shadow-window sm:rounded-t-[18px]">
        <Shot {...shot} className="w-full" />
      </div>
    </figure>
  )
}

// shortcut: read once per page load; someone who changes the setting mid-visit gets it on the next page.
export const still = matchMedia('(prefers-reduced-motion: reduce)').matches

/**
 * A recorded clip: muted and looping, playing only while it is on screen and `playing` is true. `alt` describes the clip.
 * With reduced motion it is only the poster image, described by the clip's `still`.
 */
export function Video({ clip, alt, playing = true }: VideoProps) {
  const ref = useRef<HTMLVideoElement>(null)
  useEffect(() => {
    const v = ref.current
    if (!v || !playing) return
    // play() is refused (AbortError) when a pause comes first; that is expected, so it is not logged.
    const io = new IntersectionObserver(([e]) => (e.isIntersecting ? v.play().catch(() => {}) : v.pause()), { threshold: 0.25 })
    io.observe(v)
    return () => { io.disconnect(); v.pause() }
  }, [playing])
  if (still) {
    return <img data-poster src={clip.poster} width={clip.width} height={clip.height} alt={clip.still} loading="lazy" decoding="async" className="block h-auto w-full" />
  }
  return (
    <video ref={ref} muted loop playsInline preload="metadata" poster={clip.poster} width={clip.width} height={clip.height}
      aria-label={alt} className="block h-auto w-full">
      <source src={clip.webm} type="video/webm" />
      <source src={clip.mp4} type="video/mp4" />
    </video>
  )
}

/** Pause and play for a clip: anything that moves on its own needs a way to stop it. */
export function ClipToggle({ held, onClick, className }: { held: boolean; onClick: () => void; className?: string }) {
  return (
    <button type="button" onClick={onClick}
      className={cn('inline-flex h-8 items-center gap-1.5 rounded-full px-3 type-small text-muted-foreground transition-colors duration-(--dur-fast) hover:bg-muted hover:text-foreground [&_svg]:size-3.5', className)}>
      {held ? <Play aria-hidden="true" /> : <Pause aria-hidden="true" />}
      {held ? 'Play clip' : 'Pause clip'}
    </button>
  )
}

/**
 * A recorded clip on the page. The recording already shows the window on Sniff's blue desk, so it gets only the
 * frame's corners, not a second backdrop. Pause sits under it, right-aligned; with reduced motion there is nothing to pause.
 */
export function Clip({ className, ...video }: VideoProps & { className?: string }) {
  const [held, setHeld] = useState(false)
  return (
    <div className={className}>
      <div className="overflow-hidden rounded-2xl" style={{ background: 'var(--tone-blue)' }}>
        <Video {...video} playing={!held} />
      </div>
      {!still && (
        <div className="mt-2 flex justify-end">
          <ClipToggle held={held} onClick={() => setHeld(!held)} className="-mr-3" />
        </div>
      )}
    </div>
  )
}
