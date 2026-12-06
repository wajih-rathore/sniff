import { useRef, type ReactNode } from 'react'
import { cn } from 'cn'
import { useParallax } from '@/motion'
import search from '@/assets/shots/search.webp'
import answer from '@/assets/shots/answer.webp'
import overview from '@/assets/shots/overview.webp'
import review from '@/assets/shots/review.webp'
import settingsAi from '@/assets/shots/settings-ai.webp'
import addFolder from '@/assets/shots/add-folder.webp'

// Screenshots of the app in mock mode (fictional demo data), taken at 2x; width and height are the 1x size.
export const shots = {
  search: { src: search, width: 880, height: 528 },
  answer: { src: answer, width: 880, height: 256 },
  overview: { src: overview, width: 880, height: 390 },
  review: { src: review, width: 880, height: 346 },
  settingsAi: { src: settingsAi, width: 880, height: 252 },
  addFolder: { src: addFolder, width: 880, height: 252 },
}

type ShotProps = { shot: (typeof shots)[keyof typeof shots]; alt: string; eager?: boolean; className?: string }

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

/** The bare window, clipped to its rounded corners, with a soft shadow. Prefer Frame on the dark page. */
export function Window({ className, ...props }: ShotProps) {
  return (
    <div className={cn('overflow-hidden rounded-[10px] shadow-window sm:rounded-[18px]', className)}>
      <Shot {...props} className="w-full" />
    </div>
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
 * How every screenshot sits on the page: the light Sniff window on a coloured desk, the bright thing on a dark page.
 * The window sits 48 px (phones 24) from the top and sides, and runs into the bottom edge.
 */
export function Frame({ tone = 'blue', label, rise = true, className, ...shot }: FrameProps) {
  const win = useRef<HTMLDivElement>(null)
  useParallax(win, { amount: rise ? 48 : 0 })
  return (
    <figure className={cn('relative overflow-hidden rounded-2xl px-6 pt-10 sm:px-12 sm:pt-14', className)} style={{ background: `var(--tone-${tone})` }}>
      {label && (
        <figcaption className="absolute top-3 left-3 inline-flex h-7 items-center gap-1.5 rounded-md bg-black/55 px-2.5 text-xs font-medium text-white [&_svg]:size-3.5">
          {label}
        </figcaption>
      )}
      <div ref={win} className="overflow-hidden rounded-t-[10px] shadow-window sm:rounded-t-[18px]">
        <Shot {...shot} className="w-full" />
      </div>
    </figure>
  )
}
