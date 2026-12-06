import { mount, PageHeader } from '@/components/layout'
import { Keys, Section } from '@/components/bits'
import { Window, shots } from '@/components/shot'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { page } from '@/links'

const toc = [
  ['open', 'Open it'],
  ['add-folder', 'Add a folder'],
  ['search', 'Search'],
  ['preview', 'Preview and open'],
  ['ask', 'Ask a question'],
  ['overview', 'Overview'],
  ['review', 'Review'],
  ['settings', 'Settings'],
  ['keyboard', 'Keyboard'],
]

const keys: [string[], string][] = [
  [['Alt', 'Shift', 'Space'], 'Show or hide Sniff from any program (Option+Shift+Space on a Mac)'],
  [['Tab'], 'Ask a question instead of searching'],
  [['Space'], 'Preview the selected result'],
  [['Enter'], 'Open the selected file'],
  [['Ctrl', 'Enter'], 'Show the file in its folder'],
  [['Esc'], 'Go back'],
  [['A'], 'Accept, in Review'],
  [['C'], 'Correct, in Review'],
  [['S'], 'Skip, in Review'],
]

const shot = 'mt-6'

function Guide() {
  return (
    <>
      <PageHeader title="Using Sniff">
        <p>How to open Sniff, add a folder, search, preview, ask a question, check details and change settings.</p>
      </PageHeader>
      <div className="mx-auto grid max-w-6xl gap-12 px-5 pt-14 pb-28 lg:grid-cols-[12rem_1fr] lg:gap-16">
        <nav aria-label="On this page" className="hidden lg:block">
          <div className="sticky top-24">
            <p className="text-sm font-semibold">On this page</p>
            <ul className="mt-3 space-y-1 border-l border-black/10">
              {toc.map(([id, label]) => (
                <li key={id}>
                  <a href={`#${id}`} className="plain -ml-px block border-l-2 border-transparent py-1 pl-4 text-[15px] text-muted-foreground hover:border-primary hover:text-foreground">{label}</a>
                </li>
              ))}
            </ul>
          </div>
        </nav>

        <div className="min-w-0 max-w-3xl space-y-16">
          <Section id="open" title="Open it">
            <p>Press <Keys k={['Alt', 'Shift', 'Space']} /> <span className="whitespace-nowrap">(<Keys k={['Option', 'Shift', 'Space']} /></span> on a Mac) from any program. Or open Sniff from the Start menu (Windows) or Applications (Mac).</p>
            <p><Keys k={['Esc']} /> hides the window. Closing the window only hides it. To stop Sniff, use <strong>Quit</strong> in the tray menu (Windows) or menu bar icon (Mac). The tray menu has Open, Settings and Quit.</p>
          </Section>

          <Section id="add-folder" title="Add a folder">
            <p>The first time, Sniff has no files to search. Choose <strong>Add a folder</strong> (or Settings &gt; Add folder). Pick one of the <strong>Suggested folders</strong>, or choose <strong>Browse...</strong> to pick any folder on the computer or a USB drive. In the Windows desktop app you can also type the full path, such as <code>C:\Users\Sam\Documents</code>.</p>
            <p>Sniff reads the folder and keeps it up to date as files are added, changed, renamed or deleted. Files in the folder can be searched by name at once. The text inside follows as Sniff reads them.</p>
            <Window shot={shots.addFolder} className={shot}
              alt="Add folder in Sniff: Suggested folders lists Documents, 120 files, about 5 minutes to read, and Downloads, 45 files, about 2 minutes to read." />
          </Section>

          <Section id="search" title="Search">
            <p>Type a word. Results appear as you type. Search finds exact words and also meaning, and it finds a word the typed one probably meant. It works on scans and photos too.</p>
            <Window shot={shots.search} className={shot} alt="Typing gas bill in Sniff and seeing a list of matching bills." />
          </Section>

          <Section id="preview" title="Preview and open">
            <p>Press <Keys k={['Space']} /> on a result to see the page next to the list. Press <Keys k={['Enter']} /> to open the file. <Keys k={['Ctrl', 'Enter']} /> shows the file in its folder (Explorer, Finder or the file manager).</p>
            <p>On Windows, a PDF result on page 2 or later opens in Microsoft Edge at that page. On Mac and Linux, files open on page 1.</p>
          </Section>

          <Section id="ask" title="Ask a question">
            <p>Type your question and press <Keys k={['Tab']} />. For example: “how much was my gas bill”. Totals, dates, counts and expiries are worked out by code. The answer lists the source files and pages.</p>
            <p>If two files give different values, Sniff shows both and you pick the right one. Press <Keys k={['Tab']} /> again for the details, and <Keys k={['Esc']} /> to go back.</p>
            <Window shot={shots.answer} className={shot}
              alt="An answer in Sniff: asked when does my ID card expire, it shows 12 Feb 2027, the expiry date in 68 days, and the ID card it came from, page 1." />
          </Section>

          <Section id="overview" title="Overview">
            <p>Type <code>/overview</code> and press <Keys k={['Enter']} />. Overview is a summary: files read, documents by type, upcoming expiries, details not found, copies that disagree, and details to check. Choose a row for more.</p>
            <Window shot={shots.overview} className={shot}
              alt="The Overview screen in Sniff: files read, documents by type, upcoming expiries, details not found, copies that disagree and details to check." />
          </Section>

          <Section id="review" title="Review">
            <p>Type <code>/review</code> and press <Keys k={['Enter']} />. Review lists the values Sniff is unsure of. Each value sits next to the part of the page it was read from. Choose:</p>
            <ul className="space-y-2">
              <li className="flex gap-3"><Keys k={['A']} /><span><strong>Accept</strong>: the value is right.</span></li>
              <li className="flex gap-3"><Keys k={['C']} /><span><strong>Correct</strong>: type the right value.</span></li>
              <li className="flex gap-3"><Keys k={['S']} /><span><strong>Skip</strong>: decide later.</span></li>
            </ul>
            <p>Nothing is saved until you choose.</p>
            <Window shot={shots.review} className={shot}
              alt="The Review screen with Accept, Correct and Skip buttons next to a highlighted amount on a bill." />
          </Section>

          <Section id="settings" title="Settings">
            <p>Type <code>/settings</code> and press <Keys k={['Enter']} />. Changes save as you make them.</p>
            <dl className="divide-y divide-black/[.07] overflow-hidden rounded-2xl bg-white ring-1 ring-black/[.06]">
              {[
                ['Folders', <>The folders Sniff reads, with how many files each has. Add a folder, or choose “Remove from Sniff” on a folder. This removes its documents from search. Your files on disk are never touched.</>],
                ['Pause reading', <>While Sniff is reading, the start list shows <strong>Pause reading</strong>. Search keeps working. Choose Resume reading to continue.</>],
                ['AI', <>Provider (Off, This laptop, Groq, Anthropic), Preview what is sent, and This laptop's model. See the <a href={page.privacy}>privacy page</a>.</>],
                ['Advanced > Start when you sign in', <>Starts Sniff in the tray when you sign in to your computer.</>],
                ['Hotkey', <>Change the shortcut that opens Sniff.</>],
              ].map(([term, text]) => (
                <div key={term as string} className="grid gap-1 px-5 py-4 sm:grid-cols-[13rem_1fr] sm:gap-6">
                  <dt className="font-medium">{term}</dt>
                  <dd className="text-[#3a3a42]">{text}</dd>
                </div>
              ))}
            </dl>
            <Window shot={shots.settingsAi} className={shot}
              alt="The AI settings in Sniff: Provider is Off, with Preview what is sent and This laptop's model." />
          </Section>

          <Section id="keyboard" title="Keyboard">
            <div className="overflow-hidden rounded-2xl bg-white ring-1 ring-black/[.06]">
              <Table className="text-[15px]">
                <TableHeader>
                  <TableRow className="hover:bg-transparent">
                    <TableHead className="h-11 px-5">Keys</TableHead>
                    <TableHead className="h-11 px-5">What it does</TableHead>
                  </TableRow>
                </TableHeader>
                <TableBody>
                  {keys.map(([k, text]) => (
                    <TableRow key={text}>
                      <TableCell className="px-5 py-3"><Keys k={k} /></TableCell>
                      <TableCell className="px-5 py-3 whitespace-normal">{text}</TableCell>
                    </TableRow>
                  ))}
                </TableBody>
              </Table>
            </div>
          </Section>
        </div>
      </div>
    </>
  )
}

mount(<Guide />)
