import { useRef, type ReactNode } from 'react'
import { ArrowRight, Check, Cpu, HardDrive, Monitor, RefreshCw, ClipboardCheck, Wifi, Settings, type LucideIcon } from 'lucide-react'
import { Button } from '@/components/ui/button'
import { Keys } from '@/components/bits'
import { mount } from '@/components/layout'
import { DownloadButton, knownOS } from '@/components/download'
import { Clip, Frame, clips, shots } from '@/components/shot'
import { page } from '@/links'
import { files, version } from '@/release'
import { Mark, ScrollTrigger, gsap, useMotion, useReveal, useTextReveal } from '@/motion'

function Hero() {
  const title = useRef<HTMLHeadingElement>(null)
  const rest = useRef<HTMLDivElement>(null)
  useTextReveal(title, { load: true })
  useReveal(rest, { load: true, delay: 0.35 })
  return (
    <section aria-labelledby="hero-title" className="wrap pt-20 pb-20 sm:pt-28 sm:pb-28">
      <div ref={rest} className="mx-auto max-w-frame">
        <h1 id="hero-title" ref={title} className="max-w-3xl type-display">Find any document by what is in it, not its name</h1>
        <p data-reveal className="mt-6 max-w-column type-lead text-muted-foreground">
          Type “passport” and your passport comes up, even when it is a phone photo called IMG_2231.jpg in a backup folder.
          No digging through folders. Ask a question and get the answer with <Mark>the page it came from</Mark>.
        </p>
        <div data-reveal className="mt-10 flex flex-wrap items-start gap-3">
          <DownloadButton />
          {knownOS && (
            <Button asChild variant="secondary" size="lg">
              <a href={page.install}>Other systems</a>
            </Button>
          )}
        </div>
        <p data-reveal className="mt-5 type-small text-faint">Version {version}. Free. Works on Windows, Mac and Linux.</p>
        <div data-reveal className="mt-14 sm:mt-16">
          <Clip clip={clips.open} alt="Typing passport in Sniff: Alex Morgan, passport comes first; Space shows its page, a phone photo named IMG_2231.jpg, and Enter opens it." />
        </div>
      </div>
    </section>
  )
}

/** A section's h2 rises in line by line; everything marked data-reveal inside follows as it scrolls in. */
function Block({ id, title, lead, children, className }: { id: string; title: string; lead?: ReactNode; children: ReactNode; className?: string }) {
  const h2 = useRef<HTMLHeadingElement>(null)
  const body = useRef<HTMLDivElement>(null)
  useTextReveal(h2)
  useReveal(body)
  return (
    <section aria-labelledby={id} className="border-t border-border py-20 sm:py-28">
      <div ref={body} className="wrap">
        <div className={className ?? 'mx-auto max-w-frame'}>
          <h2 id={id} ref={h2} className="max-w-column type-title">{title}</h2>
          {lead && <p data-reveal className="mt-5 max-w-column type-lead text-muted-foreground">{lead}</p>}
          {children}
        </div>
      </div>
    </section>
  )
}

const features: { title: string; text: ReactNode; frame?: ReactNode }[] = [
  {
    title: 'Work files too, however deep the folder',
    text: (
      <>
        <p>Sniff reads any PDF, Word, PowerPoint or text file, so reports, contracts and slides are found the same way. Type “find the Q2 report from last year” and the 2025 report comes first, above this year's. “The signed Acme NDA” works too.</p>
        <p>Work files are found by their name and the words inside them. Sorting, details and Review are only for personal papers, such as bills, IDs and receipts.</p>
      </>
    ),
    frame: <Clip clip={clips.find} alt="Typing find the Q2 report from last year in Sniff: Q2 2025 sales report.pdf comes first, above the 2026 report; Space shows its first page and Enter opens it." />,
  },
  {
    title: 'Search by what is inside',
    text: (
      <>
        <p>Type a word and Sniff shows every file that contains it, scanned pages and phone photos included. Type “laptop” and you get the receipt, the warranty card and the insurance policy.</p>
        <p>Press <Keys k={['Space']} /> to see the page, and <Keys k={['Enter']} /> to open the file.</p>
        <p><a href={`${page.faq}#different`}>How is this different from Windows search?</a></p>
      </>
    ),
    frame: <Clip clip={clips.search} alt="Typing laptop in Sniff: the Northwind Electronics receipt, the Northwind warranty card and the Harbor Insurance policy come up, and Space shows where each one mentions the laptop." />,
  },
  {
    title: 'Answers worked out by code, with the page',
    text: (
      <>
        <p>Press <Keys k={['Tab']} /> and ask a question like “how much did I spend on electricity this year?” Totals, dates and counts are calculated by code from your documents, not guessed.</p>
        <p>Each answer shows the files and pages it came from. If two copies of a bill disagree, Sniff shows both and you choose.</p>
      </>
    ),
    frame: <Clip clip={clips.total} alt="Asking how much did I spend on electricity this year in Sniff: two copies of the November bill disagree, so it shows $1,297.30 or $1,306.30; after picking the right value, the total is $1,297.30 from 12 documents." />,
  },
  {
    title: 'Details to check, and expiry reminders',
    text: (
      <>
        <p>From bills, receipts, IDs and other personal papers, Sniff pulls out dates, amounts and ID numbers. Review shows each one next to the part of the page it was read from, and you choose Accept, Correct or Skip.</p>
        <p>Sniff also reminds you a week before a passport, ID card, warranty or insurance policy expires, or before a bill is due.</p>
      </>
    ),
    frame: (
      <Frame shot={shots.review} tone="sand" label={<><ClipboardCheck aria-hidden="true" />Review</>}
        alt="The Review screen: a Brightline Energy bill for Nov 2026 on the left with $123.64 highlighted, and on the right the amount due with the buttons Accept, Correct and Skip." />
    ),
  },
]

/*
  The page's scroll scene: a thin line runs down the three features and fills in indigo as you read,
  like the selection bar in Sniff's own list. Each number lights up when the line reaches it.
*/
function Features() {
  const list = useRef<HTMLOListElement>(null)
  useMotion(list, (el) => {
    const fill = el.querySelector('[data-fill]')
    const nums = Array.from(el.querySelectorAll<HTMLElement>('[data-num]'))
    gsap.fromTo(fill, { scaleY: 0 }, {
      scaleY: 1, ease: 'none',
      scrollTrigger: { trigger: el, start: 'top 60%', end: 'bottom 60%', scrub: 0.6 },
    })
    nums.forEach((n) => ScrollTrigger.create({
      trigger: n, start: 'top 60%',
      onEnter: () => { n.dataset.on = 'true' },
      onLeaveBack: () => { n.dataset.on = 'false' },
    }))
    return () => nums.forEach((n) => { n.dataset.on = 'false' })
  })
  return (
    <Block id="what" title="What it does"
      lead="Sniff reads the documents already on your computer: bills, receipts, passports, ID cards, certificates, scans and phone photos, and work files like reports, contracts and slides.">
      <ol ref={list} className="relative mt-16">
        <span aria-hidden="true" className="absolute top-0 bottom-0 left-3.5 hidden w-px bg-border sm:block" />
        <span aria-hidden="true" data-fill className="absolute top-0 bottom-0 left-3.5 hidden w-px origin-top scale-y-0 bg-brand sm:block" />
        {features.map((f, i) => (
          <li key={f.title} className="relative pb-16 last:pb-0 sm:pl-16 sm:pb-20">
            <span data-num data-on="false" aria-hidden="true"
              className="mb-4 flex size-7 items-center justify-center rounded-full bg-background type-micro tabular-nums text-muted-foreground shadow-[inset_0_0_0_1px_var(--border-strong)] transition-[color,box-shadow] duration-(--dur-slow) ease-out data-[on=true]:text-brand data-[on=true]:shadow-[inset_0_0_0_1px_var(--brand)] sm:absolute sm:top-0 sm:left-0 sm:mb-0">
              {i + 1}
            </span>
            <div data-reveal>
              <h3 className="type-heading sm:pt-0.5">{f.title}</h3>
              <div className="mt-3 max-w-column space-y-3 type-body text-muted-foreground">{f.text}</div>
            </div>
            {f.frame && <div data-reveal className="mt-10">{f.frame}</div>}
          </li>
        ))}
      </ol>
    </Block>
  )
}

const steps = [
  { title: 'Read', text: 'Sniff reads PDFs, Word and PowerPoint files and text files page by page. Scans and photos are read with text recognition.' },
  { title: 'Sort', text: 'It works out what each personal document is, such as a bill, a receipt or an ID card. Other files are found by their name and text.' },
  { title: 'Find the details', text: 'It reads dates, amounts and expiry dates next to their printed labels, and checks each value against the page.' },
  { title: 'Answer', text: 'Totals, dates and counts are worked out by code. Other questions get the best matching passages.' },
]

function HowItWorks() {
  return (
    <Block id="how" title="How it works">
      <ol className="mt-12 grid gap-x-8 gap-y-10 sm:grid-cols-2 lg:grid-cols-4">
        {steps.map((s, i) => (
          <li key={s.title} data-reveal className="border-t border-border-strong pt-5">
            <span className="type-small text-faint tabular-nums" aria-hidden="true">{i + 1}</span>
            <h3 className="mt-3 type-heading">{s.title}</h3>
            <p className="mt-2 type-body text-muted-foreground">{s.text}</p>
          </li>
        ))}
      </ol>
      <p data-reveal className="mt-12 flex gap-3 type-body text-muted-foreground">
        <RefreshCw className="mt-1 size-4 shrink-0 text-faint" aria-hidden="true" />
        Sniff keeps watching your folders and re-reads only what changed.
      </p>
    </Block>
  )
}

const privacy = [
  'Nothing leaves your computer unless you turn something on.',
  'Sniff starts with AI switched off. Cloud AI stays off until you choose it.',
  'ID cards, passports and bank statements are never sent unless you allow each type.',
]

function Privacy() {
  return (
    <Block id="private" title="Private, works offline, AI is optional">
      <div className="mt-5 grid gap-10 lg:grid-cols-[5fr_7fr] lg:gap-12">
        <div data-reveal>
          <p className="type-lead text-muted-foreground">
            Your documents stay on your computer. After a one-time download of 54 MB, Sniff works without the internet.
          </p>
          <p className="mt-6 type-body">
            <a href={page.privacy}>What can leave your computer, and when</a>
          </p>
        </div>
        <ul data-reveal className="divide-y divide-border border-y border-border">
          {privacy.map((p) => (
            <li key={p} className="flex gap-4 py-4 type-body">
              <Check className="mt-1 size-4 shrink-0 text-brand" aria-hidden="true" />
              {p}
            </li>
          ))}
        </ul>
      </div>
      <div data-reveal className="mt-16">
        <Frame shot={shots.settingsAi} tone="sage" label={<><Settings aria-hidden="true" />Settings</>}
          alt="Sniff settings for AI: Provider is Off, with rows for Preview what is sent and This laptop's model." />
      </div>
    </Block>
  )
}

const needs: { icon: LucideIcon; text: string }[] = [
  { icon: Monitor, text: 'Windows 10 or 11, a Mac with macOS 15 or later, or 64-bit Linux with glibc 2.35 or later (Ubuntu 22.04, Debian 12, Fedora 36 and later).' },
  { icon: Cpu, text: 'No graphics card needed.' },
  { icon: HardDrive, text: 'About 550 MB of disk space for the app and its search model, plus about 1.4 GB if you choose the AI model that runs on your laptop.' },
  { icon: Wifi, text: 'Internet once, for the first start (54 MB).' },
]

const systems = [
  { id: 'windows', name: 'Windows', detail: `.exe, ${files.windows.size}` },
  { id: 'mac', name: 'Mac', detail: `Apple silicon ${files.macArm.size}, Intel ${files.macIntel.size}` },
  { id: 'linux', name: 'Linux', detail: `.deb ${files.deb.size}, AppImage ${files.appImage.size}` },
]

function GetIt() {
  return (
    <Block id="need" title="What you need" className="mx-auto grid max-w-frame gap-y-8 lg:grid-cols-2 lg:grid-rows-[auto_1fr] lg:gap-x-16">
      <ul data-reveal className="divide-y divide-border border-y border-border lg:col-start-1 lg:self-start">
        {needs.map(({ icon: Icon, text }) => (
          <li key={text} className="flex gap-4 py-4 type-body text-muted-foreground">
            <Icon className="mt-1 size-4 shrink-0 text-faint" aria-hidden="true" />
            {text}
          </li>
        ))}
      </ul>
      <div data-reveal className="mt-4 rounded-2xl bg-card p-6 shadow-raised sm:p-8 lg:col-start-2 lg:row-span-2 lg:row-start-1 lg:mt-0 lg:self-start">
        <h2 className="type-heading">Get Sniff {version}</h2>
        <p className="mt-2 type-body text-muted-foreground">Free. The install steps show how to get past the first-start warning.</p>
        <DownloadButton className="mt-6" />
        <ul className="mt-8 divide-y divide-border border-t border-border">
          {systems.map((s) => (
            <li key={s.id}>
              <a href={`${page.install}#${s.id}`}
                className="plain group -mx-3 flex items-center justify-between gap-4 rounded-lg px-3 py-4 transition-colors duration-(--dur-fast) hover:bg-muted">
                <span>
                  <span className="block type-body text-foreground">{s.name}</span>
                  <span className="block type-small text-faint tabular-nums">{s.detail}</span>
                </span>
                <span className="inline-flex items-center gap-1.5 type-small whitespace-nowrap text-muted-foreground transition-colors duration-(--dur-fast) group-hover:text-foreground">
                  Install steps <ArrowRight className="size-3.5" aria-hidden="true" />
                </span>
              </a>
            </li>
          ))}
        </ul>
      </div>
    </Block>
  )
}

mount(
  <>
    <Hero />
    <Features />
    <HowItWorks />
    <Privacy />
    <GetIt />
  </>,
)
