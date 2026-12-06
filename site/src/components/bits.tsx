import { useState, type ReactNode } from 'react'
import { Check, Copy } from 'lucide-react'
import { cn } from 'cn'
import { Kbd } from '@/components/ui/kbd'

/** Keys pressed together, e.g. <Keys k={['Alt', 'Shift', 'Space']} />. */
export function Keys({ k }: { k: string[] }) {
  return (
    <span className="inline-flex items-center gap-1 align-middle whitespace-nowrap">
      {k.map((key, i) => (
        <span key={key} className="inline-flex items-center gap-1">
          {i > 0 && <span className="text-muted-foreground" aria-hidden="true">+</span>}
          <Kbd className="h-6 min-w-6 rounded-md bg-white px-1.5 text-[13px] text-foreground shadow-[0_1px_0_rgb(0_0_0/.12)] ring-1 ring-black/10">{key}</Kbd>
        </span>
      ))}
    </span>
  )
}

/** A command to type in a terminal, with a Copy button. */
export function Command({ children }: { children: string }) {
  const [copied, setCopied] = useState(false)
  const copy = () => navigator.clipboard?.writeText(children).then(() => {
    setCopied(true)
    setTimeout(() => setCopied(false), 1600)
  })
  return (
    <div className="mt-3 flex items-center gap-2 rounded-xl bg-[#1e1b4b] py-1.5 pr-1.5 pl-4 text-indigo-50">
      <pre className="min-w-0 flex-1 py-1.5 text-[13.5px] leading-relaxed whitespace-pre-wrap [overflow-wrap:anywhere]"><code>{children}</code></pre>
      <button type="button" onClick={copy}
        className="inline-flex h-8 shrink-0 items-center gap-1.5 rounded-lg px-2.5 text-[13px] font-medium text-indigo-100 hover:bg-white/10 focus-visible:ring-2 focus-visible:ring-indigo-300 focus-visible:outline-none">
        {copied ? <Check className="size-3.5" aria-hidden="true" /> : <Copy className="size-3.5" aria-hidden="true" />}
        <span aria-live="polite">{copied ? 'Copied' : 'Copy'}</span>
      </button>
    </div>
  )
}

/** Numbered steps with coloured markers. */
export function Steps({ children, className }: { children: ReactNode; className?: string }) {
  return <ol className={cn('steps space-y-5', className)}>{children}</ol>
}

export function Step({ children }: { children: ReactNode }) {
  return <li className="relative pl-12 text-[15.5px] leading-relaxed">{children}</li>
}

/** A section of a text page: an anchored h2 and its text. */
export function Section({ id, title, children, className }: { id: string; title: string; children: ReactNode; className?: string }) {
  return (
    <section aria-labelledby={id} className={cn('scroll-mt-24', className)}>
      <h2 id={id} className="text-2xl font-semibold tracking-[-0.02em] sm:text-[1.75rem]">{title}</h2>
      <div className="mt-4 space-y-4 text-[16px] leading-relaxed text-[#2e2e36]">{children}</div>
    </section>
  )
}
