import { useRef, type ReactNode } from 'react'
import { Asterisk, Ban, CalendarPlus, Cloud, Download, Eye, Laptop, Plug, ScanText, ScrollText, type LucideIcon } from 'lucide-react'
import { mount, PageHeader } from '@/components/layout'
import { Frame, shots } from '@/components/shot'
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from '@/components/ui/table'
import { Mark, useReveal, useTextReveal } from '@/motion'
import { doc, page } from '@/links'

const leaves: { icon: LucideIcon; feature: string; when: string; what: ReactNode }[] = [
  { icon: Cloud, feature: 'A cloud AI provider', when: 'Settings > AI',
    what: 'Small pieces only: the lines around a detail the rules could not read, your question, or the few passages an answer is written from. Never a whole document. Sent to the provider you chose.' },
  { icon: ScanText, feature: 'Read scans and photos', when: 'Settings > AI. Off unless you turn it on and confirm.',
    what: <>Every scan and photo that has text, <span className="text-foreground">ID cards included</span>, because Sniff cannot tell what a picture shows before it is read. Sent to the provider you chose, which reads 4 at a time. Pictures without text stay on your computer. If the provider cannot be reached, your computer reads them.</> },
  { icon: CalendarPlus, feature: 'Google Calendar reminders', when: 'Only when you click “Add to Google Calendar” on a date',
    what: 'The event title, the date and the file name, to Google. Not the document text. Without Google, Sniff can save a reminder as a calendar file instead.' },
  { icon: Download, feature: 'First start', when: 'Once',
    what: 'Sniff downloads two model files: the search model from the Ollama registry (registry.ollama.ai) and the reader for scans and photos from ModelScope (www.modelscope.cn), 54 MB in total. No documents are sent.' },
  { icon: Plug, feature: 'Agent access (MCP)', when: 'Only if you add Sniff to an AI assistant such as Claude Code',
    what: 'The snippets and facts it asks for, for the types you allow, to that assistant and its model. Every call is logged.' },
]

const choices: { name: string; note?: string; need: ReactNode; where: string; stays: boolean }[] = [
  { name: 'Off', note: 'The default', need: 'Nothing', where: 'Nowhere', stays: true },
  { name: 'This laptop', need: 'A one-time download of 1.4 GB from Settings\u00a0>\u00a0AI', where: 'Nowhere. The model runs on your computer.', stays: true },
  { name: 'Groq (free tier)', need: <>A free key from <a href="https://console.groq.com/keys">console.groq.com/keys</a></>, where: 'Groq', stays: false },
  { name: 'Anthropic (Claude)', need: 'Your own Anthropic key', where: 'Anthropic', stays: false },
  { name: 'OpenAI-compatible', need: 'A base URL, a model and a key: OpenAI, OpenRouter, a local Ollama or LM Studio, and others', where: 'That server', stays: false },
]

const facts: { id: string; icon: LucideIcon; title: string; body: ReactNode }[] = [
  { id: 'never-sent', icon: Ban, title: 'What is never sent',
    body: 'ID cards, passports, transcripts, bank statements, offer letters and unsorted files are never sent unless you allow each type. Other types send only the lines near a missing detail.' },
  { id: 'masking', icon: Asterisk, title: 'Masking', body: 'ID numbers are masked in everything that is sent.' },
  { id: 'preview', icon: Eye, title: 'Preview what is sent',
    body: <>Settings &gt; AI &gt; <span className="font-medium text-foreground">Preview what is sent</span> shows exactly what would go, before you turn anything on. With This laptop, it says nothing leaves the laptop.</> },
  { id: 'logs', icon: ScrollText, title: 'Logs',
    body: <>Sniff writes its logs on your computer only. See the <a href={`${page.faq}#troubleshooting`}>FAQ</a> for where they are. When an AI assistant uses Sniff through agent access, every call is logged, and Settings &gt; Agent access &gt; Access log shows the last request.</> },
]

// Phones: each row stacks, and a cell shows its column name above it (the table head is hidden there).
const stack = 'max-sm:block max-sm:p-0 sm:py-5'
const labelled = `${stack} max-sm:pt-3 max-sm:before:mb-1 max-sm:before:block max-sm:before:type-micro max-sm:before:text-faint max-sm:before:content-[attr(data-label)]`

/** An h2 that rises in on scroll, with the rest of its section revealing as it comes into view. */
function Block({ id, title, border = true, children }: { id: string; title: string; border?: boolean; children: ReactNode }) {
  const h2 = useRef<HTMLHeadingElement>(null)
  const body = useRef<HTMLDivElement>(null)
  useTextReveal(h2)
  useReveal(body)
  return (
    <section aria-labelledby={id} className={border ? 'border-t border-border py-20 sm:py-28' : 'py-20 sm:py-28'}>
      <div ref={body} className="wrap">
        <div className="max-w-frame">
          <h2 id={id} ref={h2} className="max-w-column type-title">{title}</h2>
          {children}
        </div>
      </div>
    </section>
  )
}

function Facts() {
  const list = useRef<HTMLUListElement>(null)
  useReveal(list)
  return (
    <div className="border-t border-border py-20 sm:py-28">
      <div className="wrap">
        <div className="max-w-frame">
          <ul ref={list} className="divide-y divide-border border-b border-border">
            {facts.map(({ id, icon: Icon, title, body }) => (
              <li key={id} data-reveal className="grid items-start gap-y-3 py-8 first:pt-0 sm:grid-cols-[1fr_2fr]">
                <h2 id={id} className="flex items-center gap-3 type-heading">
                  <Icon aria-hidden="true" className="size-4 shrink-0 text-faint" />
                  {title}
                </h2>
                <p className="max-w-column type-body text-muted-foreground max-sm:pl-7 sm:pt-0.5 sm:pl-3">{body}</p>
              </li>
            ))}
          </ul>
          <p className="mt-10 type-body text-muted-foreground">More detail: <a href={doc('AI_CARD.md')}>AI card</a>.</p>
        </div>
      </div>
    </div>
  )
}

function Privacy() {
  return (
    <>
      <PageHeader title="Privacy">
        <p>
          Your documents <Mark>stay on your computer</Mark>. Your index, the details Sniff found and its models are kept in Sniff's own folder on your computer
          (<a href={page.install}>where</a>). Nothing leaves your computer unless you turn one of the things below on.
        </p>
      </PageHeader>

      <Block id="what-leaves" title="What leaves your computer" border={false}>
        <div data-reveal className="mt-12">
          <Table className="sm:table-fixed">
            <TableHeader className="max-sm:hidden">
              <TableRow>
                <TableHead className="w-1/3">Feature</TableHead>
                <TableHead>What is sent, and to whom</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {leaves.map(({ icon: Icon, feature, when, what }) => (
                <TableRow key={feature} className="max-sm:block max-sm:py-5">
                  <TableCell className={stack}>
                    <div className="flex gap-3">
                      <Icon aria-hidden="true" className="mt-0.5 size-4 shrink-0 text-faint" />
                      <div>
                        <span className="block font-medium">{feature}</span>
                        <span className="mt-1 block text-faint">{when}</span>
                      </div>
                    </div>
                  </TableCell>
                  <TableCell className={`${stack} max-sm:pt-3 max-sm:pl-7`}>{what}</TableCell>
                </TableRow>
              ))}
            </TableBody>
          </Table>
        </div>
      </Block>

      <Block id="ai" title="The AI choices">
        <p data-reveal className="mt-5 max-w-column type-lead text-muted-foreground">
          AI is optional. Without it, Sniff still reads your files (including scans and photos), sorts most of them into types, finds most details with rules, searches by meaning, and answers questions about totals, dates, counts and expiries with code. Choose in <span className="font-medium text-foreground">Settings &gt; AI</span>:
        </p>
        <div data-reveal className="mt-12">
          <Table className="sm:table-fixed">
            <TableHeader className="max-sm:hidden">
              <TableRow>
                <TableHead className="w-1/3">Setting</TableHead>
                <TableHead>What you need</TableHead>
                <TableHead>Where your text goes</TableHead>
              </TableRow>
            </TableHeader>
            <TableBody>
              {choices.map((c) => {
                const Where = c.stays ? Laptop : Cloud
                return (
                  <TableRow key={c.name} className="max-sm:block max-sm:py-5">
                    <TableCell className={stack}>
                      <span className="block font-medium">{c.name}</span>
                      {c.note && <span className="mt-1 block text-faint">{c.note}</span>}
                    </TableCell>
                    <TableCell data-label="What you need" className={labelled}>{c.need}</TableCell>
                    <TableCell data-label="Where your text goes" className={labelled}>
                      <span className="flex gap-2">
                        <Where aria-hidden="true" className={`mt-0.5 size-4 shrink-0 ${c.stays ? 'text-brand' : 'text-faint'}`} />
                        {c.where}
                      </span>
                    </TableCell>
                  </TableRow>
                )
              })}
            </TableBody>
          </Table>
        </div>
        <p data-reveal className="mt-8 max-w-column type-body text-muted-foreground">
          Your key is kept in your system's password store. No AI model does arithmetic: every total, count and date comparison is computed by code.
        </p>
        <div data-reveal className="mt-12">
          <Frame shot={shots.settingsAi} alt="Sniff's AI settings: the provider is Off, with Preview what is sent and This laptop's model below it." />
        </div>
      </Block>

      <Facts />
    </>
  )
}

mount(<Privacy />)
