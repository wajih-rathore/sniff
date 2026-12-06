import { cn } from 'cn'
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

export function Window({ className, ...props }: ShotProps) {
  return (
    <div className={cn('overflow-hidden rounded-[18px] bg-[#eef0f6] shadow-window', className)}>
      <Shot {...props} className="w-full" />
    </div>
  )
}
