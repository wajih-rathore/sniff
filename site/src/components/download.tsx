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
    <div className={cn('flex flex-col items-start gap-3', className)}>
      <Button asChild size="lg">
        <a href={href}>
          <Icon aria-hidden="true" />
          {label}
          {size && <span className="font-normal text-primary-foreground/55 tabular-nums">{size}</span>}
        </a>
      </Button>
      {os === 'mac' && (
        <a href={files.macIntel.url} className="type-small text-muted-foreground underline decoration-foreground/25 underline-offset-4 hover:text-foreground">
          Intel Mac? Get this file instead ({files.macIntel.size}).
        </a>
      )}
    </div>
  )
}

/** True when the main button already leads to the install page, so an "Other systems" link would repeat it. */
export const knownOS = os !== null
