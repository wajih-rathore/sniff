import type { ReactNode } from 'react'
import { Check, Cpu, FileSearch, HardDrive, Monitor, RefreshCw, ScanText, Sigma, Wifi, type LucideIcon } from 'lucide-react'
import { cn } from 'cn'
import { Button } from '@/components/ui/button'
import { mount } from '@/components/layout'
import { DownloadButton, knownOS } from '@/components/download'
import { Shot, Window, shots } from '@/components/shot'
import { page } from '@/links'
import { files, version } from '@/release'

// The supporting colours. Each feature and step keeps one, so colour says "this is a different thing", nothing more.
const tone = {
  indigo: { chip: 'bg-indigo-100 text-indigo-700', well: 'bg-indigo-50' },
  teal: { chip: 'bg-teal-100 text-teal-800', well: 'bg-teal-50' },
  amber: { chip: 'bg-amber-100 text-amber-800', well: 'bg-amber-50' },
  rose: { chip: 'bg-rose-100 text-rose-700', well: 'bg-rose-50' },
}
type Tone = keyof typeof tone

function Hero() {
  return (
    <section aria-labelledby="hero-title" className="relative overflow-x-clip">
      {/* Sniff's desktop backdrop, fading into the page so the window sits half on it */}
      <div aria-hidden="true" className="absolute inset-x-0 top-0 h-[78%] bg-desk [mask-image:linear-gradient(to_bottom,black_75%,transparent)]" />
      <div className="relative mx-auto max-w-6xl px-5 pt-20 sm:pt-28 lg:pt-32">
        <div className="max-w-2xl">
          <h1 id="hero-title" className="text-[2.6rem] leading-[1.04] font-semibold tracking-[-0.04em] sm:text-6xl lg:text-[4.25rem]">
            Find any document by what is in it
          </h1>
          <p className="mt-6 max-w-xl text-lg leading-relaxed text-[#2e2e36] sm:text-xl">
            Including scans and photos. Ask “how much was my gas bill in March?” and get the number, with the page it came from.
          </p>
          <div className="mt-9 flex flex-wrap items-start gap-3">
            <DownloadButton />
            {knownOS && (
              <Button asChild variant="outline" className="h-12 rounded-xl border-black/10 bg-white/70 px-5 text-base hover:bg-white">
                <a href={page.install}>Other systems</a>
              </Button>
            )}
          </div>
          <p className="mt-5 text-sm text-[#45454d]">Version {version}. Free. Works on Windows, Mac and Linux.</p>
        </div>

        <div className="relative mt-14 pb-6 sm:mt-16 sm:pb-24 lg:ml-[14%]">
          {/* on a phone the window keeps a readable size and is cut by the screen edge */}
          <Window shot={shots.search} eager className="w-[600px] max-w-none sm:w-auto sm:max-w-full"
            alt="The Sniff window with the words gas bill typed in, and a list of matching gas and electricity bills below." />
          {/* the answer floats over the list, as it would after pressing Tab */}
          <Window shot={shots.answer}
            className="relative -mt-24 ml-8 w-[520px] max-w-none shadow-float sm:absolute sm:bottom-4 sm:-left-6 sm:mt-0 sm:ml-0 sm:w-[64%] lg:-left-[16%]"
            alt="An answer in Sniff: asked when does my ID card expire, it shows 12 Feb 2027 and the ID card it came from, page 1." />
        </div>
      </div>
    </section>
  )
}

function Tile({ t, icon: Icon, title, children, className, text, media }: {
  t: Tone; icon: LucideIcon; title: string; children: ReactNode; className?: string; text?: string; media: ReactNode
}) {
  return (
    <article className={cn('flex flex-col overflow-hidden rounded-[22px] bg-card shadow-soft ring-1 ring-black/[.06]', className)}>
      <div className={cn('p-7 sm:p-9', text)}>
        <span className={cn('inline-flex size-11 items-center justify-center rounded-xl', tone[t].chip)}>
          <Icon className="size-[22px]" aria-hidden="true" />
        </span>
        <h3 className="mt-5 text-xl font-semibold tracking-tight sm:text-[22px]">{title}</h3>
        <div className="mt-2.5 space-y-2 text-[15.5px] leading-relaxed text-muted-foreground">{children}</div>
      </div>
      {/* the screenshot is cut by the card's right and bottom edges */}
      <div className={cn('relative flex-1 overflow-hidden pt-7 pl-7 sm:pt-9 sm:pl-9', tone[t].well)}>{media}</div>
    </article>
  )
}

const cropped = 'max-w-none rounded-tl-[16px] shadow-float'

function Features() {
  return (
    <section aria-labelledby="what" className="mx-auto max-w-6xl px-5 pt-16 sm:pt-24">
      <h2 id="what" className="text-3xl font-semibold tracking-[-0.03em] sm:text-[2.6rem]">What it does</h2>
      <div className="mt-10 grid gap-5 lg:grid-cols-12">
        <Tile t="indigo" icon={ScanText} title="Search inside scans and photos" className="lg:col-span-12 lg:flex-row" text="lg:w-[25rem] lg:shrink-0 lg:self-center"
          media={<div className="h-64 sm:h-80 lg:h-[26rem]"><Shot shot={shots.search} className={cn(cropped, 'w-[620px] lg:w-[760px]')}
            alt="Typing gas bill in Sniff and seeing a list of matching bills, with their dates." /></div>}>
          <p>Type a word and Sniff shows the files that contain it, including scanned pages and phone photos.</p>
          <p>Press <kbd className="rounded-md bg-muted px-1.5 py-0.5 font-sans text-[13px] font-medium text-foreground">Space</kbd> to see the page before you open the file.</p>
        </Tile>
        <Tile t="teal" icon={Sigma} title="Answers worked out by code, with the page" className="lg:col-span-6"
          media={<Shot shot={shots.answer} className={cn(cropped, 'w-[620px]')}
            alt="An answer in Sniff: the date 12 Feb 2027, the expiry date of an ID card, with the ID card listed as the source, page 1." />}>
          <p>Ask a question like “how much was my gas bill?” Totals, dates and counts are calculated by code from your documents, not guessed.</p>
          <p>Each answer shows the file and page it came from. If two copies disagree, Sniff shows both and does not choose for you.</p>
        </Tile>
        <Tile t="amber" icon={FileSearch} title="Details to check, and expiry reminders" className="lg:col-span-6"
          media={<Shot shot={shots.review} className={cn(cropped, 'w-[640px]')}
            alt="The Review screen: a bill page on the left with the amount highlighted, and on the right the amount with buttons Accept, Correct and Skip." />}>
          <p>Sniff pulls out dates, amounts and ID numbers. Review shows each one next to the part of the page it was read from. You choose Accept, Correct or Skip.</p>
          <p>Sniff also reminds you a week before a passport, ID card, warranty or insurance policy expires, or before a bill is due.</p>
        </Tile>
      </div>
    </section>
  )
}

const steps: { t: Tone; title: string; text: string }[] = [
  { t: 'indigo', title: 'Read', text: 'Sniff reads PDFs, Word and PowerPoint files and text files page by page. Scans and photos are read with text recognition.' },
  { t: 'teal', title: 'Sort', text: 'It works out what each document is, such as a bill, a receipt or an ID card.' },
  { t: 'amber', title: 'Find the details', text: 'It reads dates, amounts and expiry dates next to their printed labels, and checks each value against the page.' },
  { t: 'rose', title: 'Answer', text: 'Totals, dates and counts are worked out by code. Other questions get the best matching passages.' },
]

function HowItWorks() {
  return (
    <section aria-labelledby="how" className="mx-auto max-w-6xl px-5 pt-28 sm:pt-36">
      <h2 id="how" className="text-3xl font-semibold tracking-[-0.03em] sm:text-[2.6rem]">How it works</h2>
      <ol className="mt-12 grid gap-x-8 gap-y-10 sm:grid-cols-2 lg:grid-cols-4">
        {steps.map((s, i) => (
          <li key={s.title} className="relative">
            {i < steps.length - 1 && <span aria-hidden="true" className="absolute top-5 left-14 hidden h-px w-[calc(100%-3.5rem)] bg-black/10 lg:block" />}
            <span className={cn('flex size-10 items-center justify-center rounded-full text-[15px] font-semibold tabular-nums', tone[s.t].chip)}>{i + 1}</span>
            <h3 className="mt-5 text-lg font-semibold tracking-tight">{s.title}</h3>
            <p className="mt-2 text-[15.5px] leading-relaxed text-muted-foreground">{s.text}</p>
          </li>
        ))}
      </ol>
      <p className="mt-12 flex items-center gap-3 rounded-2xl bg-white px-5 py-4 text-[15.5px] ring-1 ring-black/[.06]">
        <RefreshCw className="size-5 shrink-0 text-primary" aria-hidden="true" />
        Sniff keeps watching your folders and re-reads only what changed.
      </p>
    </section>
  )
}

function Privacy() {
  const points = [
    'Nothing leaves your computer unless you turn something on.',
    'Sniff starts with AI switched off. Cloud AI stays off until you choose it.',
    'ID cards, passports and bank statements are never sent unless you allow each type.',
  ]
  return (
    <section aria-labelledby="private" className="mx-auto max-w-6xl px-5 pt-28 sm:pt-36">
      <div className="overflow-hidden rounded-[28px] bg-[#1e1b4b] px-7 py-12 text-white sm:px-12 sm:py-16">
        <div className="grid gap-10 lg:grid-cols-2 lg:gap-16">
          <div>
            <h2 id="private" className="text-3xl font-semibold tracking-[-0.03em] sm:text-[2.4rem] sm:leading-[1.1]">Private, works offline, AI is optional</h2>
            <p className="mt-5 text-lg leading-relaxed text-indigo-100">
              Your documents stay on your computer. After a one-time download of 54 MB, Sniff works without the internet.
            </p>
            <a href={page.privacy} className="plain mt-6 inline-block font-medium text-indigo-200 underline decoration-indigo-200/40 underline-offset-4 hover:text-white hover:decoration-white">
              What can leave your computer, and when
            </a>
          </div>
          <ul className="space-y-4 lg:pt-2">
            {points.map((p) => (
              <li key={p} className="flex gap-3.5 rounded-2xl bg-white/[.06] px-5 py-4 text-[15.5px] leading-relaxed text-white ring-1 ring-white/10">
                <span className="mt-0.5 flex size-6 shrink-0 items-center justify-center rounded-full bg-teal-400/20 text-teal-200">
                  <Check className="size-3.5" strokeWidth={3} aria-hidden="true" />
                </span>
                {p}
              </li>
            ))}
          </ul>
        </div>
        <Window shot={shots.settingsAi} className="mx-auto mt-12 max-w-[880px] shadow-[0_30px_60px_-20px_rgb(0_0_0/.55)] sm:mt-16"
          alt="Sniff settings for AI: Provider is Off, with rows for Preview what is sent and This laptop's model." />
      </div>
    </section>
  )
}

const needs: { icon: LucideIcon; text: string }[] = [
  { icon: Monitor, text: 'Windows 10 or 11, a Mac with macOS 15 or later, or 64-bit Linux with glibc 2.35 or later (Ubuntu 22.04, Debian 12, Fedora 36 and later).' },
  { icon: Cpu, text: 'No graphics card needed.' },
  { icon: HardDrive, text: 'About 550 MB of disk space for the app and its search model, plus about 1.4 GB if you choose the AI model that runs on your laptop.' },
  { icon: Wifi, text: 'Internet once, for the first start (54 MB).' },
]

function GetIt() {
  const systems = [
    { id: 'windows', name: 'Windows', detail: `.exe, ${files.windows.size}` },
    { id: 'mac', name: 'Mac', detail: `Apple silicon ${files.macArm.size}, Intel ${files.macIntel.size}` },
    { id: 'linux', name: 'Linux', detail: `.deb ${files.deb.size}, AppImage ${files.appImage.size}` },
  ]
  return (
    <section aria-labelledby="need" className="mx-auto max-w-6xl px-5 pt-28 pb-28 sm:pt-36 sm:pb-36">
      <div className="grid gap-12 lg:grid-cols-[1fr_1fr] lg:gap-16">
        <div>
          <h2 id="need" className="text-3xl font-semibold tracking-[-0.03em] sm:text-[2.6rem]">What you need</h2>
          <ul className="mt-8 divide-y divide-black/[.07] border-y border-black/[.07]">
            {needs.map(({ icon: Icon, text }) => (
              <li key={text} className="flex gap-4 py-4 text-[15.5px] leading-relaxed">
                <Icon className="mt-0.5 size-5 shrink-0 text-muted-foreground" aria-hidden="true" />
                {text}
              </li>
            ))}
          </ul>
        </div>
        <div className="rounded-[28px] bg-desk p-7 sm:p-10">
          <h2 className="text-2xl font-semibold tracking-tight">Get Sniff {version}</h2>
          <p className="mt-2 text-[15.5px] text-[#33333b]">Free. The install steps show how to get past the first-start warning.</p>
          <DownloadButton className="mt-7" />
          <ul className="mt-8 divide-y divide-black/[.07] overflow-hidden rounded-2xl bg-white/80 ring-1 ring-black/[.06]">
            {systems.map((s) => (
              <li key={s.id}>
                <a href={`${page.install}#${s.id}`} className="plain group flex items-center justify-between gap-4 px-5 py-4 hover:bg-white">
                  <span>
                    <span className="block font-medium">{s.name}</span>
                    <span className="block text-sm text-muted-foreground">{s.detail}</span>
                  </span>
                  <span className="text-sm font-medium whitespace-nowrap text-primary group-hover:underline">Install steps</span>
                </a>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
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
