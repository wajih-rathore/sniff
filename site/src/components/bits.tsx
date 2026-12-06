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
          {i > 0 && <span className="text-faint" aria-hidden="true">+</span>}
          <Kbd>{key}</Kbd>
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
    <div className="mt-3 flex items-center gap-2 rounded-lg bg-card py-1.5 pr-1.5 pl-4 text-foreground shadow-raised">
      <pre className="min-w-0 flex-1 py-1.5 font-mono text-[13px] leading-relaxed whitespace-pre-wrap [overflow-wrap:anywhere]"><code>{children}</code></pre>
      <button type="button" onClick={copy}
        className="inline-flex h-8 shrink-0 items-center gap-1.5 rounded-md px-2.5 text-[13px] font-medium text-muted-foreground transition-colors duration-(--dur-fast) hover:bg-muted hover:text-foreground">
        {copied ? <Check className="size-3.5" aria-hidden="true" /> : <Copy className="size-3.5" aria-hidden="true" />}
        <span aria-live="polite">{copied ? 'Copied' : 'Copy'}</span>
      </button>
    </div>
  )
}

/** Numbered steps: hairline-ringed numbers. */
export function Steps({ children, className }: { children: ReactNode; className?: string }) {
  return <ol className={cn('steps space-y-5', className)}>{children}</ol>
}

export function Step({ children }: { children: ReactNode }) {
  return <li className="relative pl-11 type-body text-muted-foreground">{children}</li>
}

/** A section of a text page: an anchored h2 and its text. */
export function Section({ id, title, children, className }: { id: string; title: string; children: ReactNode; className?: string }) {
  return (
    <section aria-labelledby={id} className={cn('scroll-mt-24', className)}>
      <h2 id={id} className="type-title">{title}</h2>
      <div className="mt-5 max-w-column space-y-4 type-body text-muted-foreground">{children}</div>
    </section>
  )
}
