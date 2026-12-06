import { useEffect, useRef, useState, type ReactNode } from 'react'
import { Download, PackageCheck, TriangleAlert } from 'lucide-react'
import { mount, PageHeader } from '@/components/layout'
import { Command, Step, Steps, Section } from '@/components/bits'
import { Alert, AlertDescription, AlertTitle } from '@/components/ui/alert'
import { Badge } from '@/components/ui/badge'
import { Button } from '@/components/ui/button'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { doc, issues, page } from '@/links'
import { detectOS, files, releasePage, version, type File, type OS } from '@/release'

const systems: { os: OS; label: string }[] = [
  { os: 'windows', label: 'Windows' },
  { os: 'mac', label: 'Mac' },
  { os: 'linux', label: 'Linux' },
]
const fromHash = () => systems.find((s) => `#${s.os}` === location.hash)?.os ?? null

function Files({ items, note }: { items: { label: string; file: File }[]; note?: ReactNode }) {
  return (
    <div className="rounded-2xl bg-white p-6 shadow-soft ring-1 ring-black/[.06]">
      <h3 className="text-base font-semibold">Download</h3>
      {note && <p className="mt-1.5 text-[15px] text-muted-foreground">{note}</p>}
      <ul className="mt-4 space-y-2.5">
        {items.map(({ label, file }) => (
          <li key={file.name}>
            <Button asChild className="h-auto w-full justify-start gap-3 rounded-xl px-4 py-3 text-left whitespace-normal hover:bg-[#4338ca]">
              <a href={file.url}>
                <Download className="size-[18px]" aria-hidden="true" />
                <span className="min-w-0">
                  <span className="block text-[15px] font-medium">{label}</span>
                  <span className="block text-[13px] font-normal break-all text-white/80">{file.name}, {file.size}</span>
                </span>
              </a>
            </Button>
          </li>
        ))}
      </ul>
    </div>
  )
}

function Warning({ title, children }: { title: string; children: ReactNode }) {
  return (
    <Alert className="mt-4 rounded-2xl border-amber-200 bg-amber-50 px-5 py-4 text-amber-950">
      <TriangleAlert className="text-amber-700" aria-hidden="true" />
      <AlertTitle className="text-[15px] font-semibold">{title}</AlertTitle>
      <AlertDescription className="text-[15px] text-amber-950/85">{children}</AlertDescription>
    </Alert>
  )
}

function Panel({ os, title, steps, aside }: { os: OS; title: string; steps: ReactNode; aside: ReactNode }) {
  return (
    // On a phone the download comes right after the title, before the steps.
    <div className="grid gap-x-14 gap-y-6 pt-8 lg:grid-cols-[1fr_22rem] lg:grid-rows-[auto_1fr]">
      {/* scroll margin leaves the tabs in view when someone arrives at #windows, #mac or #linux */}
      <h2 id={os} className="scroll-mt-44 text-2xl font-semibold tracking-[-0.02em] sm:text-[1.75rem]">{title}</h2>
      <aside aria-label={`Download for ${title}`} className="mb-4 lg:sticky lg:top-24 lg:col-start-2 lg:row-span-2 lg:row-start-1 lg:mb-0 lg:self-start">{aside}</aside>
      <div className="min-w-0 space-y-8 text-[15.5px] leading-relaxed lg:col-start-1">{steps}</div>
    </div>
  )
}

const h3 = 'text-lg font-semibold tracking-tight'

function Windows() {
  return (
    <Panel os="windows" title="Windows 10 or 11 (64-bit)"
      aside={<>
        <Files items={[{ label: 'Download for Windows', file: files.windows }]} />
        <Warning title="Windows will warn you once">The installer is not signed yet. Steps 1 and 2 show what to click.</Warning>
      </>}
      steps={<>
        <Steps>
          <Step>Download the file. The browser may say it “isn't commonly downloaded”. Choose <strong>Keep</strong>. In Edge: the <strong>...</strong> menu, then <strong>Keep</strong>, then <strong>Show more</strong>, then <strong>Keep anyway</strong>.</Step>
          <Step>Open the file. Windows says “Windows protected your PC”. Click <strong>More info</strong>, then <strong>Run anyway</strong>.</Step>
          <Step>Sniff installs for your user only. It needs no administrator rights. It is added to the Start menu and to Settings &gt; Apps.</Step>
          <Step>Open Sniff from the Start menu. Sniff lives in the tray at the bottom right. Windows 11 hides new icons behind the ^ arrow.</Step>
        </Steps>
        <div>
          <h3 className={h3}>Where your data lives</h3>
          <p className="mt-2">Everything is in <code>%LOCALAPPDATA%\Sniff</code> (usually <code>C:\Users\&lt;you&gt;\AppData\Local\Sniff</code>).</p>
        </div>
        <div>
          <h3 className={h3}>Uninstall</h3>
          <p className="mt-2">Settings &gt; Apps &gt; Installed apps &gt; Sniff &gt; Uninstall. Your index and downloaded models stay, so a reinstall does not download again. Tick “Delete the application data” to remove them too.</p>
        </div>
      </>} />
  )
}

function Mac() {
  return (
    <Panel os="mac" title="Mac (macOS 15 or later)"
      aside={<>
        <Files note="Apple menu > About This Mac shows which chip you have."
          items={[{ label: 'Apple silicon, M1 or later', file: files.macArm }, { label: 'Intel', file: files.macIntel }]} />
        <Warning title="macOS will block the first start">Sniff is not notarised by Apple yet. Step 2 shows how to open it anyway.</Warning>
      </>}
      steps={<>
        <Steps>
          <Step>Open the .dmg and drag Sniff into Applications.</Step>
          <Step>macOS blocks the first start because Sniff is not notarised by Apple. Open Sniff and click <strong>Done</strong> on the warning. Then go to <strong>System Settings &gt; Privacy &amp; Security</strong>, scroll to the bottom and click <strong>Open Anyway</strong>. Confirm with your password.</Step>
          <Step>
            If macOS says Sniff “is damaged”, open Terminal and run this, then try again:
            <Command>xattr -dr com.apple.quarantine /Applications/Sniff.app</Command>
            <span className="mt-2 block">If you are not comfortable with Terminal, wait for a signed build.</span>
          </Step>
        </Steps>
        <p>The shortcut is Option+Shift+Space.</p>
        <div>
          <h3 className={h3}>Where your data lives</h3>
          <p className="mt-2"><code>~/Library/Application Support/Sniff</code></p>
        </div>
        <div>
          <h3 className={h3}>Uninstall</h3>
          <p className="mt-2">Quit Sniff from its menu bar icon, drag <code>/Applications/Sniff.app</code> to the Bin, and delete <code>~/Library/Application Support/Sniff</code> to remove the index and models. If you turned on start at sign-in, also delete <code>~/Library/LaunchAgents/Sniff.plist</code>.</p>
        </div>
      </>} />
  )
}

function Linux() {
  return (
    <Panel os="linux" title="Linux (64-bit)"
      aside={<>
        <Files items={[{ label: 'Ubuntu 22.04+ or Debian, .deb', file: files.deb }, { label: 'Other Linux, AppImage', file: files.appImage }]} />
        <Warning title="Not run on Linux yet">This is what the build is set up to do. If something breaks, please <a href={issues}>tell us</a>.</Warning>
      </>}
      steps={<>
        <div>
          <h3 className={h3}>With the .deb</h3>
          <Command>{`sudo apt install ./${files.deb.name}`}</Command>
          <p className="mt-3">Then run <code>sniff</code> or open Sniff from the app menu.</p>
        </div>
        <div>
          <h3 className={h3}>With the AppImage (glibc 2.35 or later)</h3>
          <Command>{`chmod +x ${files.appImage.name}`}</Command>
          <p className="mt-3">Then run it.</p>
        </div>
        <div>
          <h3 className={h3}>The shortcut on Wayland</h3>
          <p className="mt-2">On Wayland (the default on Ubuntu, Fedora and new KDE) apps cannot catch the global shortcut. Bind a system shortcut to <code>sniff --toggle</code> instead. See the <a href={`${page.faq}#troubleshooting`}>FAQ</a>.</p>
        </div>
        <div>
          <h3 className={h3}>Where your data lives</h3>
          <p className="mt-2"><code>~/.local/share/sniff</code> on most systems.</p>
        </div>
        <div>
          <h3 className={h3}>Uninstall</h3>
          <p className="mt-2"><code>sudo apt remove sniff</code>, or delete the AppImage. <code>rm -rf ~/.local/share/sniff</code> removes the index and models. Delete <code>~/.config/autostart/Sniff.desktop</code> to turn off start at sign-in.</p>
        </div>
      </>} />
  )
}

const tested: { what: string; badge: string; cls: string; text: ReactNode }[] = [
  { what: 'Windows', badge: 'Tested', cls: 'bg-teal-100 text-teal-900', text: 'Installed and used on real machines.' },
  { what: 'Mac with Apple silicon', badge: 'Tested', cls: 'bg-teal-100 text-teal-900',
    text: 'Installed and used on a GitHub-hosted Mac (6 Dec 2026). That test removed the download flag, so the warning steps above were not seen there.' },
  { what: 'Mac with Intel, and Linux', badge: 'Not installed yet', cls: 'bg-amber-100 text-amber-900',
    text: <>The files are built and their background service is checked automatically. Nobody has installed them yet. If something breaks, please <a href={issues}>tell us</a>.</> },
]

function Install() {
  const [tab, setTab] = useState<OS>(() => fromHash() ?? detectOS() ?? 'windows')
  const scrollOnChange = useRef(false)
  useEffect(() => {
    const onHash = () => {
      const os = fromHash()
      if (os) { scrollOnChange.current = true; setTab(os) }
    }
    addEventListener('hashchange', onHash)
    return () => removeEventListener('hashchange', onHash)
  }, [])
  useEffect(() => {
    if (scrollOnChange.current) document.getElementById(tab)?.scrollIntoView()
    scrollOnChange.current = false
  }, [tab])
  const choose = (v: string) => {
    setTab(v as OS)
    history.replaceState(null, '', `#${v}`)
  }

  return (
    <>
      <PageHeader title="Download and install">
        <p>
          Version {version}. The installers are not signed yet, so your computer shows a warning the first time. Below is how to get past it.{' '}
          <a href={releasePage}>All files on GitHub</a>.
        </p>
      </PageHeader>

      <div className="mx-auto max-w-6xl px-5 pt-10">
        <Tabs value={tab} onValueChange={choose}>
          <TabsList aria-label="Your computer" className="h-auto w-full gap-1 rounded-xl bg-white p-1 group-data-horizontal/tabs:h-auto shadow-soft ring-1 ring-black/[.06] sm:w-fit">
            {systems.map((s) => (
              <TabsTrigger key={s.os} value={s.os}
                className="h-10 flex-1 rounded-lg px-6 text-[15px] text-foreground/70 data-active:bg-primary data-active:text-primary-foreground data-active:shadow-none sm:flex-none">
                {s.label}
              </TabsTrigger>
            ))}
          </TabsList>
          <TabsContent value="windows"><Windows /></TabsContent>
          <TabsContent value="mac"><Mac /></TabsContent>
          <TabsContent value="linux"><Linux /></TabsContent>
        </Tabs>
      </div>

      <div className="mx-auto max-w-6xl space-y-20 px-5 pt-24 pb-28">
        <Section id="tested" title="Is it tested?">
          <ul className="divide-y divide-black/[.07] overflow-hidden rounded-2xl bg-white ring-1 ring-black/[.06]">
            {tested.map((t) => (
              <li key={t.what} className="grid gap-2 px-5 py-5 sm:grid-cols-[16rem_1fr] sm:gap-6 sm:px-6">
                <div className="flex flex-wrap items-center gap-2">
                  <span className="font-medium">{t.what}</span>
                  <Badge className={`h-6 rounded-full px-2.5 text-[12.5px] ${t.cls}`}>{t.badge}</Badge>
                </div>
                <p className="text-[15.5px] text-[#3a3a42]">{t.text}</p>
              </li>
            ))}
          </ul>
          <p><a href={doc('PLATFORM_TESTS.md')}>Test results</a></p>
        </Section>

        <Section id="first-start" title="First start">
          <div className="flex gap-4 rounded-2xl bg-white p-5 ring-1 ring-black/[.06] sm:p-6">
            <span className="flex size-10 shrink-0 items-center justify-center rounded-xl bg-sky-100 text-sky-800">
              <PackageCheck className="size-5" aria-hidden="true" />
            </span>
            <p>
              Sniff downloads 54 MB once: the search model (46 MB) and the reader for scans and photos (8 MB). It needs the internet this one time and usually takes a minute or a few. If the connection drops, it continues later where it stopped. After that Sniff works offline.
            </p>
          </div>
          <p>Then add a folder. See the <a href={page.guide}>guide</a>.</p>
        </Section>
      </div>
    </>
  )
}

mount(<Install />)
