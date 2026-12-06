import { useEffect, useRef, useState, type ReactNode } from 'react'
import { CircleCheck, CircleDashed, FolderOpen, Keyboard, Trash2 } from 'lucide-react'
import { mount, PageHeader } from '@/components/layout'
import { Command, Keys } from '@/components/bits'
import { DownloadCard, Facts, FirstRunBar, Panel, StepList } from '@/components/install/parts'
import { Tabs, TabsContent, TabsList, TabsTrigger } from '@/components/ui/tabs'
import { doc, issues, page } from '@/links'
import { Mark, useReveal, useTextReveal } from '@/motion'
import { detectOS, files, releasePage, version, type OS } from '@/release'

const systems: { os: OS; label: string }[] = [
  { os: 'windows', label: 'Windows' },
  { os: 'mac', label: 'Mac' },
  { os: 'linux', label: 'Linux' },
]
const fromHash = () => systems.find((s) => `#${s.os}` === location.hash)?.os ?? null

/** A button or menu name to click. */
const Ui = ({ children }: { children: ReactNode }) => <strong className="font-medium text-foreground">{children}</strong>

function Windows() {
  return (
    <Panel os="windows" title="Windows 10 or 11 (64-bit)"
      download={<DownloadCard items={[{ label: 'Download for Windows', file: files.windows }]}
        warning={{ title: 'Windows will warn you once', body: 'The installer is not signed yet. Steps 1 and 2 show what to click.' }} />}>
      <StepList items={[
        { title: 'Keep the download',
          body: <p>The browser may say the file “isn't commonly downloaded”. Choose <Ui>Keep</Ui>. In Edge: the <Ui>...</Ui> menu, then <Ui>Keep</Ui>, then <Ui>Show more</Ui>, then <Ui>Keep anyway</Ui>.</p> },
        { title: 'Run anyway',
          body: <p>Open the file. Windows says “Windows protected your PC”. Click <Ui>More info</Ui>, then <Ui>Run anyway</Ui>.</p> },
        { title: 'It installs for your user only',
          body: <p>It needs no administrator rights. Sniff is added to the Start menu and to Settings &gt; Apps.</p> },
        { title: 'Open Sniff from the Start menu',
          body: <p>Sniff lives in the tray at the bottom right. Windows 11 hides new icons behind the ^ arrow.</p> },
      ]} />
      <Facts items={[
        { icon: FolderOpen, label: 'Where your data lives',
          body: <>Everything is in <code>%LOCALAPPDATA%\Sniff</code> (usually <code>C:\Users\&lt;you&gt;\AppData\Local\Sniff</code>).</> },
        { icon: Trash2, label: 'Uninstall',
          body: <>Settings &gt; Apps &gt; Installed apps &gt; Sniff &gt; Uninstall. Your index and downloaded models stay, so a reinstall does not download again. Tick “Delete the application data” to remove them too.</> },
      ]} />
    </Panel>
  )
}

function Mac() {
  return (
    <Panel os="mac" title="Mac (macOS 15 or later)"
      download={<DownloadCard note="Apple menu > About This Mac shows which chip you have."
        items={[{ label: 'Apple silicon, M1 or later', file: files.macArm }, { label: 'Intel', file: files.macIntel }]}
        warning={{ title: 'macOS will block the first start', body: 'Sniff is not notarised by Apple yet. Step 2 shows how to open it anyway.' }} />}>
      <StepList items={[
        { title: 'Move Sniff to Applications', body: <p>Open the .dmg and drag Sniff into Applications.</p> },
        { title: 'Open Anyway',
          body: <p>macOS blocks the first start because Sniff is not notarised by Apple. Open Sniff and click <Ui>Done</Ui> on the warning. Then go to <Ui>System Settings &gt; Privacy &amp; Security</Ui>, scroll to the bottom and click <Ui>Open Anyway</Ui>. Confirm with your password.</p> },
        { title: 'If macOS says Sniff “is damaged”',
          body: <>
            <p>Open Terminal and run this, then try again:</p>
            <Command>xattr -dr com.apple.quarantine /Applications/Sniff.app</Command>
            <p className="mt-3">If you are not comfortable with Terminal, wait for a signed build.</p>
          </> },
      ]} />
      <Facts items={[
        { icon: Keyboard, label: 'Shortcut', body: <Keys k={['Option', 'Shift', 'Space']} /> },
        { icon: FolderOpen, label: 'Where your data lives', body: <code>~/Library/Application Support/Sniff</code> },
        { icon: Trash2, label: 'Uninstall',
          body: <>Quit Sniff from its menu bar icon, drag <code>/Applications/Sniff.app</code> to the Bin, and delete <code>~/Library/Application Support/Sniff</code> to remove the index and models. If you turned on start at sign-in, also delete <code>~/Library/LaunchAgents/Sniff.plist</code>.</> },
      ]} />
    </Panel>
  )
}

function Linux() {
  return (
    <Panel os="linux" title="Linux (64-bit)"
      download={<DownloadCard items={[{ label: 'Ubuntu 22.04+ or Debian, .deb', file: files.deb }, { label: 'Other Linux, AppImage', file: files.appImage }]}
        warning={{ title: 'Not run on Linux yet', body: <>This is what the build is set up to do. If something breaks, please <a href={issues}>tell us</a>.</> }} />}>
      <StepList numbered={false} items={[
        { title: 'With the .deb',
          body: <>
            <Command>{`sudo apt install ./${files.deb.name}`}</Command>
            <p className="mt-3">Then run <code>sniff</code> or open Sniff from the app menu.</p>
          </> },
        { title: 'With the AppImage',
          body: <>
            <p>Needs glibc 2.35 or later.</p>
            <Command>{`chmod +x ${files.appImage.name}`}</Command>
            <p className="mt-3">Then run it.</p>
          </> },
      ]} />
      <Facts items={[
        { icon: Keyboard, label: 'The shortcut on Wayland',
          body: <>On Wayland (the default on Ubuntu, Fedora and new KDE) apps cannot catch the global shortcut. Bind a system shortcut to <code>sniff --toggle</code> instead. See the <a href={`${page.faq}#troubleshooting`}>FAQ</a>.</> },
        { icon: FolderOpen, label: 'Where your data lives', body: <><code>~/.local/share/sniff</code> on most systems.</> },
        { icon: Trash2, label: 'Uninstall',
          body: <><code>sudo apt remove sniff</code>, or delete the AppImage. <code>rm -rf ~/.local/share/sniff</code> removes the index and models. Delete <code>~/.config/autostart/Sniff.desktop</code> to turn off start at sign-in.</> },
      ]} />
    </Panel>
  )
}

const tested: { what: string; ok: boolean; text: ReactNode }[] = [
  { what: 'Windows', ok: true, text: 'Installed and used on real machines.' },
  { what: 'Mac with Apple silicon', ok: true,
    text: 'Installed and used on a GitHub-hosted Mac (6 Dec 2026). That test removed the download flag, so the warning steps above were not seen there.' },
  { what: 'Mac with Intel, and Linux', ok: false,
    text: <>The files are built and their background service is checked automatically. Nobody has installed them yet. If something breaks, please <a href={issues}>tell us</a>.</> },
]

function Tested() {
  const title = useRef<HTMLHeadingElement>(null)
  const body = useRef<HTMLDivElement>(null)
  useTextReveal(title)
  useReveal(body)
  return (
    <section aria-labelledby="tested" className="scroll-mt-16 border-t border-border py-20 sm:py-28">
      <div ref={body} className="wrap">
        <h2 id="tested" ref={title} className="max-w-column type-title">Is it tested?</h2>
        <ul data-reveal className="mt-10 divide-y divide-border border-y border-border">
          {tested.map((t) => {
            const Icon = t.ok ? CircleCheck : CircleDashed
            return (
              <li key={t.what} className="grid grid-cols-[minmax(0,1fr)_auto] gap-x-6 gap-y-2 py-5 md:grid-cols-[14rem_11rem_minmax(0,1fr)] md:gap-x-8">
                <span className="type-body text-foreground">{t.what}</span>
                <span className={`flex items-center gap-2 self-start pt-0.5 type-small ${t.ok ? 'text-foreground' : 'text-faint'}`}>
                  <Icon className="size-4 shrink-0" aria-hidden="true" />{t.ok ? 'Tested' : 'Not installed yet'}
                </span>
                <p className="col-span-2 max-w-column type-body text-muted-foreground md:col-span-1">{t.text}</p>
              </li>
            )
          })}
        </ul>
        <p data-reveal className="mt-6 type-small"><a href={doc('PLATFORM_TESTS.md')}>Test results</a></p>
      </div>
    </section>
  )
}

function FirstStart() {
  const title = useRef<HTMLHeadingElement>(null)
  const body = useRef<HTMLDivElement>(null)
  useTextReveal(title)
  useReveal(body)
  return (
    <section aria-labelledby="first-start" className="scroll-mt-16 border-t border-border py-20 sm:py-28">
      <div ref={body} className="wrap grid gap-12 lg:grid-cols-[5fr_7fr] lg:items-center lg:gap-16">
        <div>
          <h2 id="first-start" ref={title} className="type-title">First start</h2>
          <div data-reveal className="mt-5 max-w-column space-y-4 type-body text-muted-foreground">
            <p>
              Sniff downloads 54 MB once: the search model (46 MB) and the reader for scans and photos (8 MB). It needs the internet this one time and usually takes a minute or a few. If the connection drops, it continues later where it stopped. After that Sniff <Mark className="text-foreground">works offline</Mark>.
            </p>
            <p>Then add a folder. See the <a href={page.guide}>guide</a>.</p>
          </div>
        </div>
        <div data-reveal><FirstRunBar /></div>
      </div>
    </section>
  )
}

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

      <div className="wrap pt-12 pb-20 sm:pb-28">
        <Tabs value={tab} onValueChange={choose}>
          <TabsList aria-label="Your computer" className="w-full sm:w-fit">
            {systems.map((s) => <TabsTrigger key={s.os} value={s.os} className="sm:px-6">{s.label}</TabsTrigger>)}
          </TabsList>
          <TabsContent value="windows"><Windows /></TabsContent>
          <TabsContent value="mac"><Mac /></TabsContent>
          <TabsContent value="linux"><Linux /></TabsContent>
        </Tabs>
      </div>

      <Tested />
      <FirstStart />
    </>
  )
}

mount(<Install />)
