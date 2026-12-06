import type { ReactNode } from 'react'
import { mount, PageHeader } from '@/components/layout'
import { Accordion, AccordionContent, AccordionItem, AccordionTrigger } from '@/components/ui/accordion'
import { issues, page } from '@/links'

const everyday: [string, ReactNode][] = [
  ['How does Sniff notice new or changed files?', 'The operating system tells Sniff when files change. A new file is noticed within milliseconds. Sniff waits 2 seconds for the file to finish copying.'],
  ['What if Sniff was closed when I added files?', 'Every watched folder is checked again at every start and every 30 minutes, so changes made while Sniff was closed are caught.'],
  ['What about files that are still downloading?', 'Half-downloaded files (.crdownload, .part, .tmp) and Word lock files (~$) are ignored.'],
  ['What if a file is open in another program?', 'Sniff tries it again after 30 seconds.'],
  ['What if a file is damaged?', 'It is shown as “not read”. The other files carry on.'],
  ['What if I unplug a USB drive?', 'Its files are not counted as deleted.'],
  ['What if I have the same file in two folders?', 'Exact copies count once.'],
  ['What if I rename or move a file?', 'Sniff recognises it by its contents, so it keeps everything it knew about it.'],
  ['What happens when I remove a folder from Sniff?', 'Its documents are removed from search. Your files on disk are never touched.'],
  ['Which file types does it read?', 'PDF, Word (.docx), PowerPoint (.pptx), .txt, .md, and images (PNG, JPG, BMP, TIFF, WebP). It does not read Excel, old .doc files or iPhone HEIC photos.'],
  ['How fast is it?', 'Measured on a 2017 4-core laptop: a search answers in about 33 ms. The first file of a new folder is searchable about 3 seconds after you add it. Text PDFs and Word files are read in milliseconds. Files can be searched by name the moment they are found, and reading can be paused.'],
  ['Why does a photo take longer?', 'A scanned page or phone photo has to be read as a picture. That takes about 6 seconds on that laptop.'],
  ['What about OneDrive?', 'Files kept only online are not downloaded. They are found by name, and read once you keep them on the PC.'],
  ['Does it work with network drives?', 'Changes made on a network drive from another computer show up within 30 minutes, because Sniff checks every watched folder again every 30 minutes.'],
  ['Does it need the internet?', 'Only once, for the first start (54 MB). After that it works offline. Cloud AI, if you turn it on, needs the internet.'],
  ['Does it need a graphics card?', 'No. It runs on the processor.'],
  ['Does my data leave my computer?', <>Not unless you turn something on. See the <a href={page.privacy}>privacy page</a>.</>],
]

const trouble: [string, ReactNode][] = [
  ['Where are the logs?', <>
    <p>Windows: the <code>logs</code> folder inside <code>%LOCALAPPDATA%\Sniff</code>. It has one log per part: desktop.log, backend.log, chat-server.log and embed-server.log.</p>
    <p>Mac: the same folders inside <code>~/Library/Application Support/Sniff</code>. Linux: inside <code>~/.local/share/sniff</code> on most systems.</p>
  </>],
  ['“Sniff\'s background service is not answering”', 'Quit Sniff from the tray (or the menu bar on a Mac) and open it again.'],
  ['The shortcut does nothing on Linux', <>
    <p>Alt+Shift+Space works on X11. On Wayland, apps cannot catch global shortcuts. Bind a system shortcut to the command <code>sniff --toggle</code>, which shows or hides the running Sniff. With the AppImage, use its full path followed by <code>--toggle</code>.</p>
    <ul className="list-disc space-y-1.5 pl-5">
      <li>GNOME: Settings &gt; Keyboard &gt; Keyboard Shortcuts &gt; View and Customise Shortcuts &gt; Custom Shortcuts &gt; +.</li>
      <li>KDE Plasma: System Settings &gt; Keyboard &gt; Shortcuts &gt; Add New &gt; Command or Script.</li>
    </ul>
  </>],
  ['There is no tray icon on GNOME', 'The tray needs AppIndicator support. Ubuntu has it. On plain GNOME, install the “AppIndicator and KStatusNotifierItem Support” extension. Without it there is no tray icon, but the shortcut still opens Sniff.'],
  ['macOS says Sniff is damaged, or blocks it', <>See the <a href={`${page.install}#mac`}>Mac steps</a>.</>],
]

function Group({ id, title, items }: { id: string; title: string; items: [string, ReactNode][] }) {
  return (
    <section aria-labelledby={id} className="scroll-mt-24">
      <h2 id={id} className="text-2xl font-semibold tracking-[-0.02em] sm:text-[1.75rem]">{title}</h2>
      <Accordion type="multiple" className="mt-6 rounded-2xl bg-white px-2 ring-1 ring-black/[.06] sm:px-3">
        {items.map(([q, a]) => (
          <AccordionItem key={q} value={q} className="border-black/[.07]">
            <AccordionTrigger className="px-3 py-5 text-base font-medium hover:no-underline hover:text-primary sm:px-4">{q}</AccordionTrigger>
            <AccordionContent className="max-w-2xl px-3 pb-5 text-[15.5px] leading-relaxed text-[#3a3a42] sm:px-4 [&_p:not(:last-child)]:mb-3">
              {typeof a === 'string' ? <p>{a}</p> : a}
            </AccordionContent>
          </AccordionItem>
        ))}
      </Accordion>
    </section>
  )
}

function Faq() {
  return (
    <>
      <PageHeader title="Questions and answers">
        <p>Common questions about Sniff, and what to do when something goes wrong.</p>
      </PageHeader>
      <div className="mx-auto max-w-6xl px-5 pt-14 pb-28">
        <div className="max-w-4xl space-y-20">
        <Group id="everyday" title="Everyday questions" items={everyday} />
        <Group id="troubleshooting" title="Troubleshooting" items={trouble} />
        <p className="text-[16px]">Still stuck? <a href={issues}>Report a problem</a>.</p>
        </div>
      </div>
    </>
  )
}

mount(<Faq />)
