/*
  Sniff's motion helpers, on GSAP + ScrollTrigger + SplitText (all free under GSAP's standard licence).
  Rules every helper keeps (see site/DESIGN.md, "Motion"):
  - Content is in the page and visible without them. Only GSAP hides things, in a layout effect, right before it animates them.
  - With prefers-reduced-motion: reduce nothing runs: no hiding, no splitting, no movement.
  - Only transform and opacity move. Everything is undone on unmount (useGSAP context + matchMedia).
*/
import { useRef, type ReactNode, type RefObject } from 'react'
import gsap from 'gsap'
import { ScrollTrigger } from 'gsap/ScrollTrigger'
import { SplitText } from 'gsap/SplitText'
import { useGSAP } from '@gsap/react'
import { cn } from 'cn'

gsap.registerPlugin(useGSAP, ScrollTrigger, SplitText)

/** The motion tokens, in seconds. power4.out is the same curve as --ease-out in CSS. */
export const motion = { ease: 'power4.out', fast: 0.16, base: 0.24, slow: 0.8, text: 1, stagger: 0.08 } as const

gsap.defaults({ ease: motion.ease, duration: motion.slow })

// Web fonts change line breaks and section heights; measure the scroll triggers again once they are in.
document.fonts?.ready.then(() => ScrollTrigger.refresh())

type Scope = RefObject<HTMLElement | null>

/** Runs `fn` only when the visitor allows motion. All it creates is reverted on unmount or when the setting changes. */
export function useMotion(scope: Scope, fn: (el: HTMLElement) => void | (() => void)) {
  useGSAP(() => {
    const el = scope.current
    if (!el) return
    const mm = gsap.matchMedia()
    mm.add('(prefers-reduced-motion: no-preference)', () => fn(el), el)
    return () => mm.revert()
  }, { scope })
}

type RevealOptions = {
  /** Play on page load instead of on scroll (hero, page header). */
  load?: boolean
  /** Seconds to wait before starting; with load, use it to follow the title. */
  delay?: number
  /** Distance to rise, in px. Keep 16 to 32. */
  y?: number
  stagger?: number
}

/**
 * Fades and lifts content in. Targets the children marked `data-reveal` inside the ref, or the ref itself when none are.
 * On scroll each item reveals when its top passes 88% of the viewport; items in view together come in as one staggered group.
 */
export function useReveal(scope: Scope, { load = false, delay = 0, y = 24, stagger = motion.stagger }: RevealOptions = {}) {
  useMotion(scope, (el) => {
    const marked = el.querySelectorAll<HTMLElement>('[data-reveal]')
    const items = marked.length ? Array.from(marked) : [el]
    if (load) {
      gsap.from(items, { autoAlpha: 0, y, stagger, delay })
      return
    }
    gsap.set(items, { autoAlpha: 0, y })
    const show = (batch: Element[]) => gsap.to(batch, { autoAlpha: 1, y: 0, stagger, delay, overwrite: true })
    // onLeave too: if the page opens already scrolled past an item (a #link), it is shown, never left hidden.
    ScrollTrigger.batch(items, { start: 'top 88%', once: true, onEnter: show, onLeave: show })
  })
}

type TextRevealOptions = {
  load?: boolean
  delay?: number
  /** Lines rise out of a mask (headings). Words suit a short lead. */
  by?: 'lines' | 'words'
}

/**
 * Reveals a heading line by line: each line rises out of its own mask. Screen readers get the whole text
 * (SplitText puts it in aria-label and hides the pieces). Use on h1/h2 only, one per section.
 */
export function useTextReveal(scope: Scope, { load = false, delay = 0, by = 'lines' }: TextRevealOptions = {}) {
  useMotion(scope, (el) => {
    const split = SplitText.create(el, {
      type: by === 'lines' ? 'lines' : 'words,lines',
      mask: by,
      autoSplit: true, // re-split when fonts load or the width changes
      onSplit: (self) =>
        gsap.from(by === 'lines' ? self.lines : self.words, {
          yPercent: 110,
          duration: motion.text,
          stagger: by === 'lines' ? 0.1 : 0.04,
          delay,
          scrollTrigger: load ? undefined : { trigger: el, start: 'top 88%', toggleActions: 'play play none none' },
        }),
    })
    return () => split.revert()
  })
}

/**
 * Drifts an element from `amount` px below its place up to its place while its container scrolls into view.
 * Use only on the window inside a screenshot Frame (Frame does it for you).
 */
export function useParallax(scope: Scope, { amount = 48 }: { amount?: number } = {}) {
  useMotion(scope, (el) => {
    if (!amount) return
    gsap.fromTo(el, { y: amount }, {
      y: 0,
      ease: 'none',
      scrollTrigger: { trigger: el.parentElement ?? el, start: 'top bottom', end: 'top 30%', scrub: 0.6 },
    })
  })
}

/**
 * The signature: a highlighter stroke under a short phrase, drawn left to right when it scrolls in,
 * like Sniff marking the value it read on a page. Once per page, 2 to 5 words, never inside a useTextReveal heading.
 */
export function Mark({ children, className }: { children: ReactNode; className?: string }) {
  const ref = useRef<HTMLSpanElement>(null)
  useMotion(ref, (el) => {
    gsap.from(el.firstElementChild, {
      scaleX: 0,
      duration: motion.text,
      delay: 0.3,
      scrollTrigger: { trigger: el, start: 'top 85%', toggleActions: 'play play none none' },
    })
  })
  return (
    <span ref={ref} className={cn('relative isolate whitespace-nowrap text-foreground', className)}>
      <span aria-hidden="true" className="absolute inset-x-[-0.1em] bottom-[0.02em] -z-10 h-[0.32em] origin-left rounded-[2px] bg-mark/60" />
      {children}
    </span>
  )
}

export { gsap, ScrollTrigger, useGSAP }
