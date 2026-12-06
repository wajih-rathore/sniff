import { useRef, useState, type ReactNode } from 'react'
import { Download, TriangleAlert, type LucideIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { gsap, motion, useMotion, useTextReveal } from '@/motion'
import type { File, OS } from '@/release'

// The panel shown on load follows the page title in; panels opened later by a tab come in at once.
let first = true

/** One system's instructions: title, download card (beside the steps on wide screens, above them on phones), steps, facts. */
export function Panel({ os, title, download, children }: { os: OS; title: string; download: ReactNode; children: ReactNode }) {
  const ref = useRef<HTMLDivElement>(null)
  const h2 = useRef<HTMLHeadingElement>(null)
  const [delay] = useState(() => { const d = first ? 0.4 : 0; first = false; return d })
  useTextReveal(h2, { load: true, delay })
  useMotion(ref, (el) => {
    gsap.from(el.querySelectorAll('[data-enter]'), { autoAlpha: 0, y: 16, stagger: motion.stagger, delay: delay + 0.1 })
    const lines = el.querySelectorAll('[data-line]') // none in an unnumbered list
    if (lines.length) gsap.from(lines, { scaleY: 0, transformOrigin: 'top', stagger: motion.stagger, delay: delay + 0.3 })
  })
  return (
    <div ref={ref} className="grid gap-x-16 gap-y-10 pt-12 lg:grid-cols-[minmax(0,1fr)_22rem] lg:grid-rows-[auto_1fr]">
      {/* scroll margin keeps the tabs in view when someone arrives at #windows, #mac or #linux */}
      <h2 id={os} ref={h2} className="scroll-mt-28 type-title">{title}</h2>
      <aside data-enter aria-label={`Download for ${title}`}
        className="lg:sticky lg:top-24 lg:col-start-2 lg:row-span-2 lg:row-start-1 lg:self-start">
        {download}
      </aside>
      <div className="min-w-0 lg:col-start-1">{children}</div>
    </div>
  )
}

/** The files for one system: the first is the main button. The warning sits under a hairline in the same card. */
export function DownloadCard({ items, note, warning }: {
  items: { label: string; file: File }[]
  note?: ReactNode
  warning: { title: string; body: ReactNode }
}) {
  return (
    <div className="rounded-2xl bg-card p-6 shadow-raised">
      <h3 className="type-heading">Download</h3>
      {note && <p className="mt-1 type-small text-muted-foreground">{note}</p>}
      <ul className="mt-5 space-y-4">
        {items.map(({ label, file }, i) => (
          <li key={file.name}>
            <Button asChild size="lg" variant={i === 0 ? 'default' : 'secondary'} className="w-full justify-start">
              <a href={file.url}><Download aria-hidden="true" />{label}</a>
            </Button>
            <p className="mt-2 pl-5 type-small text-faint">
              <span className="font-mono break-all">{file.name}</span>, <span className="tabular-nums">{file.size}</span>
            </p>
          </li>
        ))}
      </ul>
      <div className="mt-6 flex gap-3 border-t border-border pt-5 type-small">
        <TriangleAlert className="mt-0.5 size-4 shrink-0 text-brand" aria-hidden="true" />
        <div>
          <p className="font-medium text-foreground">{warning.title}</p>
          <p className="mt-1 text-muted-foreground">{warning.body}</p>
        </div>
      </div>
    </div>
  )
}

export type StepItem = { title: ReactNode; body: ReactNode }

/** Steps with ringed numbers joined by a hairline. Unnumbered: alternatives (a dot, no line). */
export function StepList({ items, numbered = true }: { items: StepItem[]; numbered?: boolean }) {
  const List = numbered ? 'ol' : 'ul'
  return (
    <List>
      {items.map((s, i) => (
        <li key={i} data-enter className="relative grid grid-cols-[2rem_minmax(0,1fr)] gap-x-5 pb-10 last:pb-0">
          {numbered && i < items.length - 1 && (
            <span data-line aria-hidden="true" className="absolute top-10 bottom-2 left-4 w-px -translate-x-1/2 bg-border-strong" />
          )}
          <span aria-hidden="true" className="flex size-8 items-center justify-center rounded-full border border-border-strong type-small text-foreground tabular-nums">
            {numbered ? i + 1 : <span className="size-1.5 rounded-full bg-faint" />}
          </span>
          <div className="pt-0.5">
            <h3 className="type-heading">{s.title}</h3>
            <div className="mt-2 type-body text-muted-foreground">{s.body}</div>
          </div>
        </li>
      ))}
    </List>
  )
}

/** Label and answer rows between hairlines: where the data lives, how to uninstall. */
export function Facts({ items }: { items: { icon: LucideIcon; label: string; body: ReactNode }[] }) {
  return (
    <dl className="mt-16 divide-y divide-border border-y border-border">
      {items.map(({ icon: Icon, label, body }) => (
        <div key={label} data-enter className="grid gap-x-8 gap-y-2 py-5 sm:grid-cols-[12rem_minmax(0,1fr)]">
          <dt className="flex items-start gap-3 type-body text-foreground">
            <Icon className="mt-1 size-4 shrink-0 text-faint" aria-hidden="true" />{label}
          </dt>
          <dd className="type-body text-muted-foreground">{body}</dd>
        </div>
      ))}
    </dl>
  )
}

const firstRun = [
  { label: 'Search model', mb: 46, fill: 'bg-foreground' },
  { label: 'Reader for scans and photos', mb: 8, fill: 'bg-faint' },
]

/** What the first start downloads, drawn as one bar that fills like the download does. */
export function FirstRunBar() {
  const ref = useRef<HTMLDivElement>(null)
  useMotion(ref, (el) => {
    gsap.from(el.querySelectorAll('[data-fill]'), {
      scaleX: 0, transformOrigin: 'left center', duration: motion.text, stagger: 0.6,
      scrollTrigger: { trigger: el, start: 'top 85%' },
    })
  })
  return (
    <div ref={ref} className="rounded-2xl bg-card p-6 shadow-raised sm:p-8">
      <p className="type-small text-faint">Downloaded once, on the first start</p>
      <p className="mt-1 type-heading tabular-nums">54 MB</p>
      <div className="mt-6 flex h-2 gap-1" aria-hidden="true">
        {firstRun.map((p) => <span key={p.label} data-fill className={`rounded-full ${p.fill}`} style={{ flex: `${p.mb} 1 0` }} />)}
      </div>
      <dl className="mt-6 space-y-3 type-small">
        {firstRun.map((p) => (
          <div key={p.label} className="flex items-center gap-3">
            <span className={`size-2 shrink-0 rounded-full ${p.fill}`} aria-hidden="true" />
            <dt className="flex-1 text-muted-foreground">{p.label}</dt>
            <dd className="text-foreground tabular-nums">{p.mb} MB</dd>
          </div>
        ))}
      </dl>
    </div>
  )
}
