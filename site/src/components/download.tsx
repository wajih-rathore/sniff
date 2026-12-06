import { ArrowRight, Download } from 'lucide-react'
import { cn } from 'cn'
import { Button } from '@/components/ui/button'
import { page } from '@/links'
import { detectOS, files } from '@/release'

const os = detectOS()

/** The main download button: the right file for this computer, or the install page when the system is unknown. */
export function DownloadButton({ className }: { className?: string }) {
  const [href, label, size] =
    os === 'windows' ? [files.windows.url, 'Download for Windows', files.windows.size]
    : os === 'mac' ? [files.macArm.url, 'Download for Mac', files.macArm.size]
    : os === 'linux' ? [`${page.install}#linux`, 'Install on Linux', '']
    : [page.install, 'Download Sniff', '']
  const Icon = size ? Download : ArrowRight
  return (
    <div className={cn('flex flex-col items-start gap-2.5', className)}>
      <Button asChild className="h-12 gap-2.5 rounded-xl px-5 text-base shadow-[0_1px_2px_rgb(30_27_75/.2),0_8px_20px_-8px_rgb(79_70_229/.6)] hover:bg-[#4338ca]">
        <a href={href}>
          <Icon className="size-[18px]" aria-hidden="true" />
          {label}
          {size && <span className="font-normal text-white/80">{' '}{size}</span>}
        </a>
      </Button>
      {os === 'mac' && (
        <a href={files.macIntel.url} className="text-sm">Intel Mac? Get this file instead ({files.macIntel.size}).</a>
      )}
    </div>
  )
}

/** True when the main button already leads to the install page, so an "Other systems" link would repeat it. */
export const knownOS = os !== null
