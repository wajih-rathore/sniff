import type { ReactNode } from 'react'
import { mount, PageHeader } from '@/components/layout'
import { Section } from '@/components/bits'
import { Badge } from '@/components/ui/badge'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { doc, page } from '@/links'

const leaves: [string, string, string][] = [
  ['A cloud AI provider', 'Settings > AI',
    'Small pieces only: the lines around a detail the rules could not read, your question, or the few passages an answer is written from. Never a whole document. Sent to the provider you chose.'],
  ['Read scans and photos', 'Settings > AI. Off unless you turn it on and confirm.',
    'Every scan and photo that has text, ID cards included, because Sniff cannot tell what a picture shows before it is read. Sent to the provider you chose, which reads 4 at a time. Pictures without text stay on your computer. If the provider cannot be reached, your computer reads them.'],
  ['Google Calendar reminders', 'Only when you click “Add to Google Calendar” on a date',
    'The event title, the date and the file name, to Google. Not the document text. Without Google, Sniff can save a reminder as a calendar file instead.'],
  ['First start', 'Once',
    'Sniff downloads two model files: the search model from the Ollama registry (registry.ollama.ai) and the reader for scans and photos from ModelScope (www.modelscope.cn), 54 MB in total. No documents are sent.'],
  ['Agent access (MCP)', 'Only if you add Sniff to an AI assistant such as Claude Code',
    'The snippets and facts it asks for, for the types you allow, to that assistant and its model. Every call is logged.'],
]

const choices: { name: string; need: ReactNode; where: string; stays: boolean; isDefault?: boolean }[] = [
  { name: 'Off', need: 'Nothing', where: 'Nowhere', stays: true, isDefault: true },
  { name: 'This laptop', need: 'A one-time download of 1.4 GB from Settings > AI', where: 'Nowhere. The model runs on your computer.', stays: true },
  { name: 'Groq (free tier)', need: <>A free key from <a href="https://console.groq.com/keys">console.groq.com/keys</a></>, where: 'Groq', stays: false },
  { name: 'Anthropic (Claude)', need: 'Your own Anthropic key', where: 'Anthropic', stays: false },
]

function Privacy() {
  return (
    <>
      <PageHeader title="Privacy">
        <p>
          Your documents stay on your computer. Your index, the details Sniff found and its models are kept in Sniff's own folder on your computer
          (<a href={page.install}>where</a>). Nothing leaves your computer unless you turn one of the things below on.
        </p>
      </PageHeader>

      <div className="mx-auto max-w-6xl space-y-20 px-5 pt-14 pb-28">
        <Section id="what-leaves" title="What leaves your computer">
          <div className="overflow-hidden rounded-2xl bg-white ring-1 ring-black/[.06]">
            <Table className="text-[15px]">
              <TableHeader className="bg-muted/60">
                <TableRow className="hover:bg-transparent">
                  <TableHead className="h-11 w-[34%] px-5">Feature</TableHead>
                  <TableHead className="h-11 px-5">What is sent, and to whom</TableHead>
                </TableRow>
              </TableHeader>
              <TableBody>
                {leaves.map(([feature, when, what]) => (
                  <TableRow key={feature} className="hover:bg-transparent">
                    <TableCell className="px-5 py-4 align-top whitespace-normal">
                      <span className="block font-medium">{feature}</span>
                      <span className="mt-0.5 block text-sm text-muted-foreground">{when}</span>
                    </TableCell>
                    <TableCell className="px-5 py-4 align-top leading-relaxed whitespace-normal">{what}</TableCell>
                  </TableRow>
                ))}
              </TableBody>
            </Table>
          </div>
        </Section>

        <Section id="ai" title="The AI choices">
          <p className="max-w-3xl">
            AI is optional. Without it, Sniff still reads your files (including scans and photos), sorts most of them into types, finds most details with rules, searches by meaning, and answers questions about totals, dates, counts and expiries with code. Choose in <strong>Settings &gt; AI</strong>:
          </p>
          <ul className="grid gap-4 sm:grid-cols-2">
            {choices.map((c) => (
              <li key={c.name} className="rounded-2xl bg-white p-5 ring-1 ring-black/[.06] sm:p-6">
                <div className="flex flex-wrap items-center gap-2">
                  <h3 className="text-lg font-semibold tracking-tight">{c.name}</h3>
                  {c.isDefault && <Badge className="h-6 rounded-full bg-indigo-100 px-2.5 text-[12.5px] text-indigo-800">The default</Badge>}
                </div>
                <dl className="mt-3 space-y-2 text-[15px]">
                  <div><dt className="inline font-medium">What you need: </dt><dd className="inline text-[#3a3a42]">{c.need}</dd></div>
                  <div className="flex items-start gap-2">
                    <span aria-hidden="true" className={`mt-[7px] size-2 shrink-0 rounded-full ${c.stays ? 'bg-teal-600' : 'bg-amber-500'}`} />
                    <div><dt className="inline font-medium">Where your text goes: </dt><dd className="inline text-[#3a3a42]">{c.where}</dd></div>
                  </div>
                </dl>
              </li>
            ))}
          </ul>
          <p className="max-w-3xl">Your key is kept in your system's password store. No AI model does arithmetic: every total, count and date comparison is computed by code.</p>
        </Section>

        <div className="grid gap-x-12 gap-y-14 md:grid-cols-2">
          <Section id="never-sent" title="What is never sent">
            <p>ID cards, passports, transcripts, bank statements, offer letters and unsorted files are never sent unless you allow each type. Other types send only the lines near a missing detail.</p>
          </Section>
          <Section id="masking" title="Masking">
            <p>ID numbers are masked in everything that is sent.</p>
          </Section>
          <Section id="preview" title="Preview what is sent">
            <p>Settings &gt; AI &gt; <strong>Preview what is sent</strong> shows exactly what would go, before you turn anything on. With This laptop, it says nothing leaves the laptop.</p>
          </Section>
          <Section id="logs" title="Logs">
            <p>Sniff writes its logs on your computer only. See the <a href={`${page.faq}#troubleshooting`}>FAQ</a> for where they are. When an AI assistant uses Sniff through agent access, every call is logged, and Settings &gt; Agent access &gt; Access log shows the last request.</p>
          </Section>
        </div>

        <p className="text-[16px]">More detail: <a href={doc('AI_CARD.md')}>AI card</a>.</p>
      </div>
    </>
  )
}

mount(<Privacy />)
