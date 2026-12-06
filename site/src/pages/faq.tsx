import { useEffect, useRef, useState, type ReactNode } from 'react'
import { mount, PageHeader } from '@/components/layout'
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion'
import { useReveal, useTextReveal } from '@/motion'
import { issues, page } from '@/links'

type QA = [string, ReactNode]

const groups: { id: string; title: string; items: QA[] }[] = [
  {
    id: 'different',
    title: 'Sniff and other search',
    items: [
      ['How is this different from Windows search?', <>
        <p>Windows search finds files by their name and, for some file types, by the words inside.</p>
        <p>Sniff reads every page, scans and photos included. It knows what each personal document is (a passport, a bill, a receipt), finds details such as expiry dates and amounts, and answers questions with the page the answer came from. Unless you turn something on, everything stays on your computer.</p>
      </>],
    ],
  },
  {
    id: 'changes',
    title: 'New and changed files',
    items: [
      ['How does Sniff notice new or changed files?', 'The operating system tells Sniff when files change. A new file is noticed within milliseconds. Sniff waits 2 seconds for the file to finish copying.'],
      ['What if Sniff was closed when I added files?', 'Every watched folder is checked again at every start and every 30 minutes, so changes made while Sniff was closed are caught.'],
      ['What about files that are still downloading?', 'Half-downloaded files (.crdownload, .part, .tmp) and Word lock files (~$) are ignored.'],
      ['What if a file is open in another program?', 'Sniff tries it again after 30 seconds.'],
      ['What if a file is damaged?', 'It is shown as “not read”. The other files carry on.'],
      ['What if I have the same file in two folders?', 'Exact copies count once.'],
      ['What if I rename or move a file?', 'Sniff recognises it by its contents, so it keeps everything it knew about it.'],
      ['What happens when I remove a folder from Sniff?', 'Its documents are removed from search. Your files on disk are never touched.'],
    ],
  },
  {
    id: 'drives',
    title: 'Drives and OneDrive',
    items: [
      ['What if I unplug a USB drive?', 'Its files are not counted as deleted.'],
      ['What about OneDrive?', 'Files kept only online are not downloaded. They are found by name, and read once you keep them on the PC.'],
      ['Does it work with network drives?', 'Changes made on a network drive from another computer show up within 30 minutes, because Sniff checks every watched folder again every 30 minutes.'],
    ],
  },
  {
    id: 'speed',
    title: 'File types and speed',
    items: [
      ['Which file types does it read?', 'PDF, Word (.docx), PowerPoint (.pptx), .txt, .md, and images (PNG, JPG, BMP, TIFF, WebP). It does not read Excel, old .doc files or iPhone HEIC photos.'],
      ['How fast is it?', 'Measured on a 2017 4-core laptop: a search answers in about 33 ms. The first file of a new folder is searchable about 3 seconds after you add it. Text PDFs and Word files are read in milliseconds. Files can be searched by name the moment they are found, and reading can be paused.'],
      ['Why does a photo take longer?', 'A scanned page or phone photo has to be read as a picture. That takes about 6 seconds on that laptop.'],
    ],
  },
  {
    id: 'internet',
    title: 'Internet, hardware and privacy',
    items: [
      ['Does it need the internet?', 'Only once, for the first start (54 MB). After that it works offline. Cloud AI, if you turn it on, needs the internet.'],
      ['Does it need a graphics card?', 'No. It runs on the processor.'],
      ['Does my data leave my computer?', <>Not unless you turn something on. See the <a href={page.privacy}>privacy page</a>.</>],
    ],
  },
  {
    id: 'troubleshooting',
    title: 'Troubleshooting',
    items: [
      ['Where are the logs?', <>
        <p>Windows: the <code>logs</code> folder inside <code>%LOCALAPPDATA%\Sniff</code>. It has one log per part: desktop.log, backend.log, chat-server.log and embed-server.log.</p>
        <p>Mac: the same folders inside <code>~/Library/Application Support/Sniff</code>. Linux: inside <code>~/.local/share/sniff</code> on most systems.</p>
      </>],
      ['“Sniff\'s background service is not answering”', 'Quit Sniff from the tray (or the menu bar on a Mac) and open it again.'],
      ['The shortcut does nothing on Linux', <>
        <p>Alt+Shift+Space works on X11. On Wayland, apps cannot catch global shortcuts. Bind a system shortcut to the command <code>sniff --toggle</code>, which shows or hides the running Sniff. With the AppImage, use its full path followed by <code>--toggle</code>.</p>
        <ul className="list-disc space-y-2 pl-5">
          <li>GNOME: Settings &gt; Keyboard &gt; Keyboard Shortcuts &gt; View and Customise Shortcuts &gt; Custom Shortcuts &gt; +.</li>
          <li>KDE Plasma: System Settings &gt; Keyboard &gt; Shortcuts &gt; Add New &gt; Command or Script.</li>
        </ul>
      </>],
      ['There is no tray icon on GNOME', 'The tray needs AppIndicator support. Ubuntu has it. On plain GNOME, install the “AppIndicator and KStatusNotifierItem Support” extension. Without it there is no tray icon, but the shortcut still opens Sniff.'],
      ['macOS says Sniff is damaged, or blocks it', <>See the <a href={`${page.install}#mac`}>Mac steps</a>.</>],
    ],
  },
]

/** The topic index: sticky beside the questions on wide screens, a contents list above them on phones. */
function Topics() {
  const nav = useRef<HTMLElement>(null)
  const [active, setActive] = useState(groups[0].id)
  useReveal(nav, { load: true, delay: 0.35 })
  // The current topic is the last one whose top has passed the middle of the screen (the first one at the top of the page).
  useEffect(() => {
    const sections = groups.map((g) => document.getElementById(g.id)!).reverse()
    const update = () => setActive((sections.find((s) => s.getBoundingClientRect().top < innerHeight / 2) ?? sections.at(-1)!).id)
    update()
    addEventListener('scroll', update, { passive: true })
    return () => removeEventListener('scroll', update)
  }, [])
  return (
    <nav ref={nav} aria-label="Topics" className="lg:sticky lg:top-24 lg:max-w-xs lg:self-start">
      <ul className="divide-y divide-border border-y border-border">
        {groups.map((g) => (
          <li key={g.id}>
            <a href={`#${g.id}`} aria-current={active === g.id ? 'true' : undefined}
              className="plain flex items-baseline justify-between gap-4 py-3 type-small text-muted-foreground transition-colors duration-(--dur-fast) hover:text-foreground aria-[current]:text-foreground">
              {g.title}
              <span className="tabular-nums text-faint">{g.items.length}</span>
            </a>
          </li>
        ))}
      </ul>
    </nav>
  )
}

function Group({ id, title, items, first, children }: { id: string; title: string; items: QA[]; first: boolean; children?: ReactNode }) {
  const h2 = useRef<HTMLHeadingElement>(null)
  const list = useRef<HTMLDivElement>(null)
  // The first group is on screen at load, so it follows the page title instead of starting with it.
  const delay = first ? 0.35 : 0
  useTextReveal(h2, { delay })
  useReveal(list, { delay, y: 16 })
  return (
    <section id={id} aria-labelledby={`${id}-title`}>
      <h2 id={`${id}-title`} ref={h2} className="type-title">{title}</h2>
      <div ref={list} className="mt-8">
        <Accordion type="multiple">
          {items.map(([q, a]) => (
            <AccordionItem key={q} value={q} data-reveal>
              <AccordionTrigger className="text-pretty">{q}</AccordionTrigger>
              <AccordionContent>{typeof a === 'string' ? <p>{a}</p> : a}</AccordionContent>
            </AccordionItem>
          ))}
        </Accordion>
        {children}
      </div>
    </section>
  )
}

function Faq() {
  return (
    <>
      <PageHeader title="Questions and answers">
        <p>Common questions about Sniff, and what to do when something goes wrong.</p>
      </PageHeader>
      <div className="wrap grid gap-12 py-20 sm:py-28 lg:grid-cols-[5fr_7fr]">
        <Topics />
        <div className="grid gap-20 sm:gap-24">
          {groups.map((g, i) => (
            <Group key={g.id} {...g} first={i === 0}>
              {g.id === 'troubleshooting' && (
                <p data-reveal className="mt-8 type-body text-muted-foreground">Still stuck? <a href={issues}>Report a problem</a>.</p>
              )}
            </Group>
          ))}
        </div>
      </div>
    </>
  )
}

mount(<Faq />)
