import { StrictMode, useEffect, type ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import { ArrowUpRight, Menu } from 'lucide-react'
import { cn } from 'cn'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { doc, docs, issues, page, repo, type Page } from '@/links'
import { releasePage, version } from '@/release'
import '@/index.css'

const nav: { key: Page; label: string }[] = [
  { key: 'guide', label: 'Guide' },
  { key: 'privacy', label: 'Privacy' },
  { key: 'faq', label: 'FAQ' },
]

function current(): Page {
  const name = location.pathname.split('/').pop()?.replace(/\.html$/, '') ?? ''
  return name in page && name !== 'home' ? (name as Page) : 'home'
}

export function Logo({ className }: { className?: string }) {
  return (
    <span className={cn('inline-flex items-center gap-2 text-[17px] font-semibold tracking-tight', className)}>
      <svg viewBox="0 0 32 32" className="size-7" aria-hidden="true">
        <rect width="32" height="32" rx="8" fill="#4f46e5" />
        <circle cx="14" cy="14" r="6.5" fill="none" stroke="#fff" strokeWidth="3" />
        <path d="M19 19l5.5 5.5" stroke="#fff" strokeWidth="3" strokeLinecap="round" />
      </svg>
      Sniff
    </span>
  )
}

function Header({ at }: { at: Page }) {
  const link = 'rounded-md px-3 py-2 text-[15px] font-medium text-foreground/75 transition-colors hover:text-foreground'
  return (
    <header className="sticky top-0 z-40 border-b border-black/[.06] bg-white/75 backdrop-blur-md supports-backdrop-filter:bg-white/65">
      <div className="mx-auto flex h-16 max-w-6xl items-center gap-2 px-5">
        <a href={page.home} className="-ml-1 mr-4 rounded-md px-1 py-1" aria-current={at === 'home' ? 'page' : undefined}>
          <Logo />
        </a>
        <nav aria-label="Main" className="hidden items-center gap-1 md:flex">
          {nav.map((n) => (
            <a key={n.key} href={page[n.key]} aria-current={at === n.key ? 'page' : undefined}
              className={cn(link, 'aria-[current=page]:text-primary')}>
              {n.label}
            </a>
          ))}
          <a href={repo} className={cn(link, 'inline-flex items-center gap-1')}>
            GitHub <ArrowUpRight className="size-3.5 opacity-60" aria-hidden="true" />
          </a>
        </nav>
        <div className="ml-auto flex items-center gap-2">
          <Button asChild className="h-9 px-4 text-[15px]">
            <a href={page.install} aria-current={at === 'install' ? 'page' : undefined}>Download</a>
          </Button>
          <Sheet>
            <SheetTrigger asChild>
              <Button variant="ghost" size="icon-lg" className="md:hidden" aria-label="Open the menu">
                <Menu className="size-5" />
              </Button>
            </SheetTrigger>
            <SheetContent side="right" className="w-72">
              <SheetHeader>
                <SheetTitle><Logo /></SheetTitle>
                <SheetDescription className="sr-only">Pages of the Sniff website</SheetDescription>
              </SheetHeader>
              <nav aria-label="Main" className="flex flex-col px-2">
                {([['home', 'Home'], ['install', 'Download'], ...nav.map((n) => [n.key, n.label])] as [Page, string][]).map(([key, label]) => (
                  <a key={key} href={page[key]} aria-current={at === key ? 'page' : undefined}
                    className="rounded-lg px-3 py-3 text-base font-medium hover:bg-muted aria-[current=page]:bg-accent aria-[current=page]:text-accent-foreground">
                    {label}
                  </a>
                ))}
                <a href={repo} className="inline-flex items-center gap-1 rounded-lg px-3 py-3 text-base font-medium hover:bg-muted">
                  GitHub <ArrowUpRight className="size-4 opacity-60" aria-hidden="true" />
                </a>
              </nav>
            </SheetContent>
          </Sheet>
        </div>
      </div>
    </header>
  )
}

function Footer() {
  const head = 'text-sm font-semibold text-foreground'
  const item = 'text-[15px] text-muted-foreground transition-colors hover:text-foreground'
  return (
    <footer className="border-t border-black/[.06] bg-white">
      <div className="mx-auto grid max-w-6xl gap-10 px-5 py-14 sm:grid-cols-2 lg:grid-cols-[1.4fr_1fr_1fr_1fr]">
        <div className="max-w-xs">
          <Logo />
          <p className="mt-4 text-[15px] leading-relaxed text-muted-foreground">
            Sniff is free and open source (MIT licence). Made by Ibraheem Farooq, Wajih ur Raza and Ali Aan.
          </p>
        </div>
        <nav aria-label="Using Sniff">
          <h2 className={head}>Using Sniff</h2>
          <ul className="mt-4 space-y-2.5">
            <li><a className={item} href={page.install}>Download and install</a></li>
            <li><a className={item} href={page.guide}>Guide</a></li>
            <li><a className={item} href={page.privacy}>Privacy</a></li>
            <li><a className={item} href={page.faq}>FAQ</a></li>
          </ul>
        </nav>
        <nav aria-label="Technical documents">
          <h2 className={head}>Technical documents</h2>
          <ul className="mt-4 space-y-2.5">
            {docs.map((d) => <li key={d}><a className={item} href={doc(d)}>{d}</a></li>)}
          </ul>
        </nav>
        <nav aria-label="Project">
          <h2 className={head}>Project</h2>
          <ul className="mt-4 space-y-2.5">
            <li><a className={item} href={repo}>GitHub repository</a></li>
            <li><a className={item} href={issues}>Report a problem</a></li>
            <li><a className={item} href={releasePage}>All files for version {version}</a></li>
          </ul>
        </nav>
      </div>
    </footer>
  )
}

/** The coloured band at the top of every page but Home: Sniff's desktop backdrop behind the title. */
export function PageHeader({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="bg-desk">
      <div className="mx-auto max-w-6xl px-5 pt-16 pb-14 sm:pt-24 sm:pb-16">
        <h1 className="max-w-3xl text-4xl font-semibold tracking-[-0.03em] sm:text-5xl">{title}</h1>
        {children && <div className="mt-5 max-w-2xl text-lg leading-relaxed text-[#33333b]">{children}</div>}
      </div>
    </div>
  )
}

function Layout({ children }: { children: ReactNode }) {
  const at = current()
  // The page is drawn by script, after the browser looked for #section; scroll to it once it exists.
  useEffect(() => {
    const id = decodeURIComponent(location.hash.slice(1))
    if (id) document.getElementById(id)?.scrollIntoView()
  }, [])
  return (
    <>
      <a href="#main"
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-lg focus:bg-primary focus:px-4 focus:py-2.5 focus:text-primary-foreground focus:shadow-float">
        Skip to the content
      </a>
      <Header at={at} />
      <main id="main" tabIndex={-1} className="content outline-none">{children}</main>
      <Footer />
    </>
  )
}

export function mount(content: ReactNode) {
  createRoot(document.getElementById('root')!).render(
    <StrictMode>
      <Layout>{content}</Layout>
    </StrictMode>,
  )
}
