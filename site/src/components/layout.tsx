import { StrictMode, useEffect, useRef, type ReactNode } from 'react'
import { createRoot } from 'react-dom/client'
import { ArrowUpRight, Menu } from 'lucide-react'
import { cn } from 'cn'
import { Button } from '@/components/ui/button'
import { Sheet, SheetContent, SheetDescription, SheetHeader, SheetTitle, SheetTrigger } from '@/components/ui/sheet'
import { Logo } from '@/components/logo'
import { useReveal, useTextReveal } from '@/motion'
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

export { Logo }

/** Desktop: logo (Home), Guide, Privacy, FAQ, GitHub, and the Download button. Phones: logo, Download, and a menu with every page. */
function Header({ at }: { at: Page }) {
  const link = 'rounded-full px-3 py-1.5 text-sm text-muted-foreground transition-colors duration-(--dur-fast) hover:text-foreground aria-[current=page]:text-foreground'
  return (
    <header className="sticky top-0 z-40 border-b border-border bg-background">
      <div className="wrap flex h-16 items-center gap-2">
        <a href={page.home} className="mr-5 -ml-1 rounded-md px-1 py-1" aria-current={at === 'home' ? 'page' : undefined}>
          <Logo />
        </a>
        <nav aria-label="Main" className="hidden items-center gap-1 md:flex">
          {nav.map((n) => (
            <a key={n.key} href={page[n.key]} aria-current={at === n.key ? 'page' : undefined} className={link}>
              {n.label}
            </a>
          ))}
          <a href={repo} className={cn(link, 'inline-flex items-center gap-1')}>
            GitHub <ArrowUpRight className="size-3.5 text-faint" aria-hidden="true" />
          </a>
        </nav>
        <div className="ml-auto flex items-center gap-2">
          <Button asChild size="sm">
            <a href={page.install} aria-current={at === 'install' ? 'page' : undefined}>Download</a>
          </Button>
          <Sheet>
            <SheetTrigger asChild>
              <Button variant="ghost" size="icon" className="md:hidden" aria-label="Open the menu">
                <Menu className="size-5" />
              </Button>
            </SheetTrigger>
            <SheetContent side="right" className="w-72">
              <SheetHeader className="h-16 justify-center px-5 py-0">
                <SheetTitle><Logo /></SheetTitle>
                <SheetDescription className="sr-only">Pages of the Sniff website</SheetDescription>
              </SheetHeader>
              <nav aria-label="Main" className="flex flex-col px-3">
                {([['home', 'Home'], ['install', 'Download'], ...nav.map((n) => [n.key, n.label])] as [Page, string][]).map(([key, label]) => (
                  <a key={key} href={page[key]} aria-current={at === key ? 'page' : undefined}
                    className="rounded-lg px-3 py-3 text-base text-muted-foreground transition-colors duration-(--dur-fast) hover:bg-muted hover:text-foreground aria-[current=page]:bg-muted aria-[current=page]:text-foreground">
                    {label}
                  </a>
                ))}
                <a href={repo} className="inline-flex items-center gap-1 rounded-lg px-3 py-3 text-base text-muted-foreground hover:bg-muted hover:text-foreground">
                  GitHub <ArrowUpRight className="size-4 text-faint" aria-hidden="true" />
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
  const head = 'type-micro text-faint'
  const item = 'type-small text-muted-foreground transition-colors duration-(--dur-fast) hover:text-foreground'
  return (
    <footer className="border-t border-border">
      <div className="wrap grid gap-12 py-16 sm:grid-cols-2 lg:grid-cols-[1.4fr_1fr_1fr_1fr] lg:py-20">
        <div className="max-w-xs">
          <Logo />
          <p className="mt-4 type-small text-muted-foreground">
            Sniff is free and open source (MIT licence). Made by Ibraheem Farooq, Wajih ur Raza and Ali Aan.
          </p>
        </div>
        <nav aria-label="Using Sniff">
          <h2 className={head}>Using Sniff</h2>
          <ul className="mt-4 space-y-3">
            <li><a className={item} href={page.install}>Download and install</a></li>
            <li><a className={item} href={page.guide}>Guide</a></li>
            <li><a className={item} href={page.privacy}>Privacy</a></li>
            <li><a className={item} href={page.faq}>FAQ</a></li>
          </ul>
        </nav>
        <nav aria-label="Technical documents">
          <h2 className={head}>Technical documents</h2>
          <ul className="mt-4 space-y-3">
            {docs.map((d) => <li key={d}><a className={item} href={doc(d)}>{d}</a></li>)}
          </ul>
        </nav>
        <nav aria-label="Project">
          <h2 className={head}>Project</h2>
          <ul className="mt-4 space-y-3">
            <li><a className={item} href={repo}>GitHub repository</a></li>
            <li><a className={item} href={issues}>Report a problem</a></li>
            <li><a className={item} href={releasePage}>All files for version {version}</a></li>
          </ul>
        </nav>
      </div>
    </footer>
  )
}

/** The title block at the top of every page but Home: display title and an optional lead, revealed on load. */
export function PageHeader({ title, children }: { title: string; children?: ReactNode }) {
  const h1 = useRef<HTMLHeadingElement>(null)
  const lead = useRef<HTMLDivElement>(null)
  useTextReveal(h1, { load: true })
  useReveal(lead, { load: true, delay: 0.3 })
  return (
    <div className="border-b border-border">
      <div className="wrap pt-20 pb-16 sm:pt-28 sm:pb-20">
        <h1 ref={h1} className="max-w-3xl type-display">{title}</h1>
        {children && <div ref={lead} className="mt-6 max-w-column type-lead text-muted-foreground">{children}</div>}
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
        className="sr-only focus:not-sr-only focus:fixed focus:top-3 focus:left-3 focus:z-50 focus:rounded-full focus:bg-primary focus:px-4 focus:py-2.5 focus:text-sm focus:font-medium focus:text-primary-foreground">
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
