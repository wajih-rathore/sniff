import { useRef, type ReactNode } from 'react'
import { mount, PageHeader } from '@/components/layout'
import { Keys } from '@/components/bits'
import { Tour, type TourStep } from '@/components/guide/tour'
import { Mark, useReveal, useTextReveal } from '@/motion'
import { page } from '@/links'

/** A name shown in the app: a button, a menu item, a heading. */
function Ui({ children }: { children: ReactNode }) {
  return <span className="font-medium text-foreground">{children}</span>
}

const steps: TourStep[] = [
  {
    id: 'open',
    title: 'Open it',
    visual: 'keys',
    body: <>
      <p>Press <Keys k={['Alt', 'Shift', 'Space']} /> <span className="whitespace-nowrap">(<Keys k={['Option', 'Shift', 'Space']} /></span> on a Mac) from any program. Or open Sniff from the Start menu (Windows) or Applications (Mac).</p>
      <p><Keys k={['Esc']} /> hides the window, and closing the window only hides it too. To stop Sniff, choose <Ui>Quit</Ui> in the tray menu (Windows) or the menu bar icon (Mac). The tray menu has Open, Settings and Quit.</p>
    </>,
  },
  {
    id: 'add-folder',
    title: 'Add a folder',
    visual: { shot: 'addFolder', alt: 'Add folder in Sniff: Suggested folders lists Documents, 120 files, about 5 minutes to read, and Downloads, 45 files, about 2 minutes to read.' },
    body: <>
      <p>The first time, Sniff has no files to search. Choose <Ui>Add a folder</Ui> (or Settings &gt; Add folder). Pick one of the <Ui>Suggested folders</Ui>, or choose <Ui>Browse...</Ui> to pick any folder on the computer or a USB drive. In the Windows desktop app you can also type the full path, such as <code>C:\Users\Sam\Documents</code>.</p>
      <p>Sniff reads the folder and keeps it up to date as files are added, changed, renamed or deleted. Files can be searched by name at once; the text inside follows as Sniff reads them.</p>
    </>,
  },
  {
    id: 'search',
    title: 'Search',
    visual: { shot: 'search', alt: 'Typing gas bill in Sniff and seeing a list of matching bills.' },
    body: <p>Type a word and results appear as you type. Search finds exact words and also meaning, and it finds the word you probably meant. It works on scans and photos too.</p>,
  },
  {
    id: 'preview',
    title: 'Preview and open',
    body: <>
      <p>Press <Keys k={['Space']} /> on a result to see the page next to the list. Press <Keys k={['Enter']} /> to open the file, or <Keys k={['Ctrl', 'Enter']} /> to show it in its folder (Explorer, Finder or the file manager).</p>
      <p>On Windows, a PDF result on page 2 or later opens in Microsoft Edge at that page. On Mac and Linux, files open on page 1.</p>
    </>,
  },
  {
    id: 'ask',
    title: 'Ask a question',
    visual: { shot: 'answer', alt: 'An answer in Sniff: asked when does my ID card expire, it shows 12 Feb 2027, the expiry date in 68 days, and the ID card it came from, page 1.' },
    body: <>
      <p>Type your question and press <Keys k={['Tab']} />, for example “how much was my gas bill”. Totals, dates, counts and expiries are <Mark>worked out by code</Mark>. The answer lists the source files and pages.</p>
      <p>If two files give different values, Sniff shows both and you pick the right one. Press <Keys k={['Tab']} /> again for the details, and <Keys k={['Esc']} /> to go back.</p>
    </>,
  },
  {
    id: 'overview',
    title: 'Overview',
    visual: { shot: 'overview', alt: 'The Overview screen in Sniff: files read, documents by type, upcoming expiries, details not found, copies that disagree and details to check.' },
    body: <p>Type <code>/overview</code> and press <Keys k={['Enter']} />. Overview is a summary: files read, documents by type, upcoming expiries, details not found, copies that disagree, and details to check. Choose a row for more.</p>,
  },
  {
    id: 'review',
    title: 'Review',
    visual: { shot: 'review', alt: 'The Review screen with Accept, Correct and Skip buttons next to a highlighted amount on a bill.' },
    body: <>
      <p>Type <code>/review</code> and press <Keys k={['Enter']} />. Review lists the values Sniff is unsure of, each next to the part of the page it was read from. Choose:</p>
      <ul className="divide-y divide-border border-y border-border">
        {([['A', 'Accept', 'the value is right'], ['C', 'Correct', 'type the right value'], ['S', 'Skip', 'decide later']] as const).map(([k, name, text]) => (
          <li key={k} className="flex items-center gap-4 py-3"><Keys k={[k]} /><span><Ui>{name}</Ui>: {text}</span></li>
        ))}
      </ul>
      <p>Nothing is saved until you choose.</p>
    </>,
  },
  {
    id: 'settings',
    title: 'Settings',
    visual: { shot: 'settingsAi', alt: "The AI settings in Sniff: Provider is Off, with Preview what is sent and This laptop's model." },
    body: <>
      <p>Type <code>/settings</code> and press <Keys k={['Enter']} />. Changes save as you make them.</p>
      <dl className="divide-y divide-border border-y border-border">
        {([
          ['Folders', <>The folders Sniff reads, with how many files each has. Add a folder, or choose “Remove from Sniff” on a folder to take its documents out of search. Your files on disk are never touched.</>],
          ['Pause reading', <>While Sniff is reading, the start list shows <Ui>Pause reading</Ui>. Search keeps working. Choose Resume reading to continue.</>],
          ['AI', <>Provider (Off, This laptop, Groq, Anthropic), Preview what is sent, and This laptop's model. See the <a href={page.privacy}>privacy page</a>.</>],
          ['Advanced > Start when you sign in', <>Starts Sniff in the tray when you sign in to your computer.</>],
          ['Hotkey', <>Change the shortcut that opens Sniff.</>],
        ] as const).map(([term, text]) => (
          <div key={term} className="py-4">
            <dt className="font-medium text-foreground">{term}</dt>
            <dd className="mt-1">{text}</dd>
          </div>
        ))}
      </dl>
    </>,
  },
]

const keyGroups: [string, [string[], ReactNode][]][] = [
  ['Anywhere', [
    [['Alt', 'Shift', 'Space'], <>Show or hide Sniff from any program (<span className="whitespace-nowrap">Option+Shift+Space</span> on a Mac)</>],
  ]],
  ['In Sniff', [
    [['Tab'], 'Ask a question instead of searching'],
    [['Space'], 'Preview the selected result'],
    [['Enter'], 'Open the selected file'],
    [['Ctrl', 'Enter'], 'Show the file in its folder'],
    [['Ctrl', 'K'], <>More actions for the selected row (<span className="whitespace-nowrap">Cmd+K</span> on a Mac)</>],
    [['Esc'], 'Go back'],
  ]],
  ['In Review', [
    [['A'], 'Accept'],
    [['C'], 'Correct'],
    [['S'], 'Skip'],
  ]],
]

function Keyboard() {
  const title = useRef<HTMLHeadingElement>(null)
  const body = useRef<HTMLDivElement>(null)
  useTextReveal(title)
  useReveal(body)
  return (
    <section aria-labelledby="keyboard" className="border-t border-border py-20 sm:py-28">
      <div ref={body} className="wrap grid gap-12 lg:grid-cols-[5fr_7fr]">
        <div>
          <h2 id="keyboard" ref={title} className="scroll-mt-24 type-title">Keyboard</h2>
          <p data-reveal className="mt-5 max-w-column type-lead text-muted-foreground">The shortcuts you will use most, in one place.</p>
        </div>
        <div className="space-y-10">
          {keyGroups.map(([group, rows]) => (
            <div key={group} data-reveal>
              <h3 className="type-small text-faint">{group}</h3>
              <ul className="mt-2 divide-y divide-border border-y border-border">
                {rows.map(([k, text]) => (
                  <li key={k.join('+')} className="grid gap-2 py-4 type-body text-muted-foreground sm:grid-cols-[11rem_1fr] sm:items-center sm:gap-6">
                    <Keys k={k} />
                    <span>{text}</span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      </div>
    </section>
  )
}

function Guide() {
  return (
    <>
      <PageHeader title="Using Sniff">
        <p>How to open Sniff, add a folder, search, preview, ask a question, check details and change settings.</p>
      </PageHeader>
      <Tour steps={steps} />
      <Keyboard />
    </>
  )
}

mount(<Guide />)
