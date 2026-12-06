import { useRef } from 'react'
import { Search } from 'lucide-react'
import { Shot, shots } from '@/components/shot'
import { gsap, motion, useMotion } from '@/motion'

/*
  The hero's moment: "gas bill" is typed into the Sniff window and the matching bills come in one by one.
  It is the real screenshot, always complete in the page. The extra layers below are invisible until GSAP uses them:
  a cover that hides the query and shrinks letter by letter, a caret, a blank over the result list, and each result
  row cut from the same image (clip-path) so it can rise into place. With reduced motion nothing of this runs.
*/

const shot = shots.search
// Measured on the 2x screenshot (1760 x 1056): the query's box, where each letter of "gas bill" ends, and the rows.
// The two fills below (#eff0f3 bar, #edeef3 list) are the screenshot's own background, sampled from it.
const W = 1760
const H = 1056
const q = { left: 106, right: 236, top: 36, bottom: 88 }
const letterEnds = [130, 152, 170, 182, 203, 212, 222, 232]
const rowTop = 120
const rowPitch = 92
const rows = 9
const listBottom = 960

const pct = (v: number, of: number) => `${(v / of) * 100}%`
const qWidth = q.right - q.left

// A slightly uneven rhythm, the way people type; the space takes a beat longer.
const keyTimes = [0, 0.08, 0.15, 0.27, 0.34, 0.42, 0.48, 0.55]

export function SearchWindow() {
  const win = useRef<HTMLDivElement>(null)

  useMotion(win, (el) => {
    const $ = gsap.utils.selector(el)
    const [cover, caret, blank] = [$('[data-cover]'), $('[data-caret]'), $('[data-blank]')]
    const results = $('[data-row]')
    const at = (end: number) => ({ cover: (q.right - end) / qWidth, caret: ((end - q.left) / qWidth) * 100 })

    // the empty search box, before anything is typed
    gsap.set([cover, caret, blank], { autoAlpha: 1 })
    gsap.set(cover, { scaleX: at(q.left + 2).cover })
    gsap.set(caret, { xPercent: at(q.left + 2).caret })
    gsap.set(results, { autoAlpha: 0, y: 8 })

    // starts once the window is on screen, after the hero has come in
    const tl = gsap.timeline({ delay: 1.2, scrollTrigger: { trigger: el, start: 'top 90%', once: true } })
    letterEnds.forEach((end, i) => {
      tl.set(cover, { scaleX: at(end).cover }, keyTimes[i])
      tl.set(caret, { xPercent: at(end).caret }, keyTimes[i])
    })
    tl.set(cover, { autoAlpha: 0 })
    tl.to(results, { autoAlpha: 1, y: 0, duration: 0.6, stagger: 0.05 }, '+=0.22')
    tl.to(caret, { autoAlpha: 0, duration: motion.base }, '<0.3')
    tl.set(blank, { autoAlpha: 0 })
  })

  return (
    // Same look as Frame (components/shot.tsx); built here because the moving layers sit inside the window.
    <figure className="relative overflow-hidden rounded-2xl px-6 pt-10 sm:px-12 sm:pt-14" style={{ background: 'var(--tone-blue)' }}>
      <figcaption className="absolute top-3 left-3 inline-flex h-7 items-center gap-1.5 rounded-md bg-black/55 px-2.5 text-xs font-medium text-white [&_svg]:size-3.5">
        <Search aria-hidden="true" />Search
      </figcaption>
      <div ref={win} className="relative overflow-hidden rounded-t-[10px] shadow-window sm:rounded-t-[18px]">
        <Shot shot={shot} eager className="w-full"
          alt="The Sniff window with the words gas bill typed in, and a list of matching gas and electricity bills, each with its date." />

        <div aria-hidden="true">
          <div data-blank className="absolute inset-x-0 opacity-0" style={{ top: pct(rowTop, H), height: pct(listBottom - rowTop, H), background: '#edeef3' }} />
          {Array.from({ length: rows }, (_, i) => {
            const top = rowTop + i * rowPitch
            return (
              <img key={i} data-row src={shot.src} alt="" decoding="async" className="absolute inset-0 size-full"
                style={{ clipPath: `inset(${pct(top, H)} 0 ${pct(H - top - rowPitch, H)} 0)` }} />
            )
          })}
          {/* the query's box: the cover shrinks from the left as letters appear; the caret rides its edge */}
          <div className="absolute" style={{ left: pct(q.left, W), width: pct(qWidth, W), top: pct(q.top, H), height: pct(q.bottom - q.top, H) }}>
            <div data-cover className="absolute inset-0 origin-right opacity-0" style={{ background: '#eff0f3' }} />
            <div data-caret className="absolute inset-y-[12%] left-0 w-full opacity-0">
              <span className="block h-full w-0.5 rounded-full bg-brand-strong" />
            </div>
          </div>
        </div>
      </div>
    </figure>
  )
}
