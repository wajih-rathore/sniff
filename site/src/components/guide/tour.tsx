import { useEffect, useRef, useState, type ReactNode } from 'react'
import { cn } from 'cn'
import { Clip, ClipToggle, Frame, Video, clips, shots, still } from '@/components/shot'
import { Kbd } from '@/components/ui/kbd'
import { gsap, motion, useGSAP, useReveal } from '@/motion'

export type TourStep = {
  id: string
  title: string
  body: ReactNode
  /** What the screen beside the step shows. A step without one keeps showing the one before it. */
  visual?: 'keys' | { shot: keyof typeof shots; alt: string } | { clip: keyof typeof clips; alt: string }
}

const tone = { background: 'var(--tone-blue)' }

/**
 * The guide as one scroll: on wide screens the steps run down the left while a sticky screen on the right
 * shows the matching window. On phones each step carries its own picture. Which step is current is plain
 * state (an IntersectionObserver), so it works with reduced motion too; only the swap animation is skipped.
 */
export function Tour({ steps }: { steps: TourStep[] }) {
  const [active, setActive] = useState(0)
  const [held, setHeld] = useState(false) // the visitor paused the clips
  const list = useRef<HTMLOListElement>(null)
  const root = useRef<HTMLDivElement>(null)
  useReveal(root)

  useEffect(() => {
    const items = Array.from(list.current?.children ?? [])
    // A step is current while it crosses a thin band 40% down the viewport.
    const io = new IntersectionObserver((entries) => {
      for (const e of entries) if (e.isIntersecting) setActive(items.indexOf(e.target))
    }, { rootMargin: '-40% 0px -59% 0px' })
    items.forEach((el) => io.observe(el))
    return () => io.disconnect()
  }, [])

  // For each step, the index of the step whose visual is on screen.
  const shown: number[] = []
  steps.forEach((s, i) => shown.push(s.visual ? i : shown[i - 1] ?? 0))
  const now = shown[active]
  const current = steps[now].visual

  return (
    <div ref={root} className="wrap py-20 sm:py-28 lg:grid lg:grid-cols-[5fr_7fr] lg:gap-12">
      <ol ref={list} className="space-y-20 lg:space-y-0 lg:border-l lg:border-border">
        {steps.map((s, i) => (
          <li key={s.id} id={s.id} data-on={i === active || undefined} className="group relative scroll-mt-24 lg:min-h-[72vh] lg:pb-16 lg:pl-10">
            <span aria-hidden="true"
              className="absolute top-0 -left-px hidden h-full w-px bg-brand opacity-0 transition-opacity duration-(--dur-base) ease-out group-data-on:opacity-100 lg:block" />
            <div data-reveal>
              <span aria-hidden="true" className="type-small text-faint tabular-nums transition-colors duration-(--dur-base) lg:group-data-on:text-brand">
                {String(i + 1).padStart(2, '0')}
              </span>
              <h2 className="mt-3 type-title">{s.title}</h2>
            </div>
            <div data-reveal className="mt-5 max-w-column space-y-4 type-body text-muted-foreground">{s.body}</div>
            {s.visual && (
              <div data-reveal className="mt-10 lg:hidden">
                {s.visual === 'keys'
                  ? <div className="grid place-items-center rounded-2xl py-16" style={tone}><Keycaps press={i === active} /></div>
                  : 'clip' in s.visual
                    ? <Clip clip={clips[s.visual.clip]} alt={s.visual.alt} />
                    : <Frame shot={shots[s.visual.shot]} alt={s.visual.alt} />}
              </div>
            )}
          </li>
        ))}
      </ol>

      <div className="hidden lg:block">
        <div className="sticky top-28">
          <div className="flex h-8 items-center">
            <nav aria-label="Steps" className="flex items-center gap-4">
              <span className="type-small text-faint tabular-nums">{active + 1} of {steps.length}</span>
              <ol className="flex">
                {steps.map((s, i) => (
                  <li key={s.id}>
                    <a href={`#${s.id}`} aria-label={s.title} aria-current={i === active ? 'step' : undefined}
                      className="plain group flex h-6 w-8 items-center px-0.5">
                      <span className={cn('h-0.5 w-full rounded-full transition-colors duration-(--dur-fast)',
                        i === active ? 'bg-brand' : i < active ? 'bg-muted-foreground' : 'bg-border-strong group-hover:bg-faint')} />
                    </a>
                  </li>
                ))}
              </ol>
            </nav>
            {!still && typeof current === 'object' && 'clip' in current && (
              <ClipToggle held={held} onClick={() => setHeld(!held)} className="-mr-3 ml-auto" />
            )}
          </div>
          {/* every screen is its own box (a clip already brings its desk); they swap in place */}
          <div data-reveal className="mt-4 grid">
            {steps.map((s, i) => {
              if (!s.visual) return null
              const on = i === now
              const swap = cn(
                '[grid-area:1/1] self-center transition-[opacity,translate,visibility] ease-out motion-reduce:transition-none',
                on ? 'visible opacity-100 duration-(--dur-slow)' : cn('invisible opacity-0 duration-(--dur-base)', i < now ? '-translate-y-6' : 'translate-y-6'),
              )
              if (s.visual === 'keys') {
                return <div key={s.id} className={cn(swap, 'grid place-items-center rounded-2xl py-20')} style={tone}><Keycaps press={on && i === active} /></div>
              }
              if ('clip' in s.visual) {
                return (
                  <div key={s.id} className={cn(swap, 'overflow-hidden rounded-2xl')} style={tone}>
                    <Video clip={clips[s.visual.clip]} alt={s.visual.alt} playing={on && !held} />
                  </div>
                )
              }
              return <Frame key={s.id} shot={shots[s.visual.shot]} alt={s.visual.alt} rise={false} className={swap} />
            })}
          </div>
        </div>
      </div>
    </div>
  )
}

/** The shortcut that opens Sniff, as three big keys that press down once when their step comes up. */
function Keycaps({ press }: { press: boolean }) {
  const ref = useRef<HTMLDivElement>(null)
  useGSAP(() => {
    if (!press) return
    const mm = gsap.matchMedia()
    mm.add('(prefers-reduced-motion: no-preference)', () => {
      gsap.timeline({ delay: 0.4 })
        .to('[data-slot=kbd]', { y: 3, scale: 0.97, duration: motion.fast, stagger: motion.stagger * 2 })
        .to('[data-slot=kbd]', { y: 0, scale: 1, duration: motion.base }, '+=0.3')
    })
    return () => mm.revert()
  }, { scope: ref, dependencies: [press] })

  const key = 'h-12 min-w-12 rounded-lg px-4 text-base sm:h-16 sm:min-w-16 sm:px-5 sm:text-xl'
  const plus = <span className="text-foreground/40">+</span>
  return (
    <div ref={ref} role="img" aria-label="The keys Alt, Shift and Space" className="flex items-center gap-3 sm:gap-4">
      <Kbd className={key}>Alt</Kbd>{plus}<Kbd className={key}>Shift</Kbd>{plus}<Kbd className={cn(key, 'min-w-32 sm:min-w-48')}>Space</Kbd>
    </div>
  )
}
