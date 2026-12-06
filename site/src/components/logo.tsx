import { cn } from 'cn'

/**
 * Sniff's mark: a hound's head in profile, nose raised as it sniffs. The head in the text colour (near-black on the
 * light page), indigo ear and nose, the eye cut in the page colour. Drawn on a 32 grid so it holds at 16 px.
 * public/favicon.svg is the same drawing, off-white on a dark tile.
 */
export function LogoMark({ className }: { className?: string }) {
  return (
    <svg viewBox="0 0 32 32" className={cn('size-6 shrink-0', className)} aria-hidden="true" focusable="false">
      <path
        d="M7 30 5.8 16.5a8 8 0 0 1 12-8.2l8.4-1.9a2.6 2.6 0 0 1 1.4 4.9l-7.6 4.9-3.6 3.9.6 9.9z"
        fill="var(--foreground)" stroke="var(--foreground)" strokeWidth="1.4" strokeLinejoin="round"
      />
      <path d="M8.6 9.5c2-1.6 5-1.6 6.2.2l-1.6 10.4a2 2 0 0 1-3.6.6L8 16z" fill="var(--brand-strong)" />
      <circle cx="15.9" cy="11.5" r="1.35" fill="var(--background)" />
      <circle cx="26.9" cy="8.3" r="2.1" fill="var(--brand-strong)" />
    </svg>
  )
}

/** The mark and the word Sniff, as used in the header and footer. */
export function Logo({ className }: { className?: string }) {
  return (
    <span className={cn('inline-flex items-center gap-2 text-[17px] font-medium tracking-[-0.01em] text-foreground', className)}>
      <LogoMark />
      Sniff
    </span>
  )
}
