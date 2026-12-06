import { repo } from './links'

// The current release. A new release changes only this file.
export const version = '0.3.0'

const download = `${repo}/releases/download/v${version}/`
export const releasePage = `${repo}/releases/tag/v${version}`

export type File = { name: string; size: string; url: string }
const file = (name: string, size: string): File => ({ name, size, url: download + name })

export const files = {
  windows: file(`Sniff_${version}_x64-setup.exe`, '172 MB'),
  macArm: file(`Sniff_${version}_aarch64.dmg`, '229 MB'),
  macIntel: file(`Sniff_${version}_x64.dmg`, '189 MB'),
  deb: file(`Sniff_${version}_amd64.deb`, '317 MB'),
  appImage: file(`Sniff_${version}_amd64.AppImage`, '375 MB'),
}

export type OS = 'windows' | 'mac' | 'linux'

/** The visitor's desktop system, or null for phones, tablets and anything unknown. */
export function detectOS(nav: Navigator = navigator): OS | null {
  const ua = nav.userAgent
  const platform = (nav as Navigator & { userAgentData?: { platform?: string } }).userAgentData?.platform ?? ''
  if (/Android|iPhone|iPad|iPod/i.test(ua) || /Android|iOS/i.test(platform)) return null
  if (/Win/i.test(platform) || /Windows/.test(ua)) return 'windows'
  // iPadOS Safari says "Macintosh" too; only an iPad has a touch screen
  if (/mac/i.test(platform) || /Macintosh/.test(ua)) return nav.maxTouchPoints > 1 ? null : 'mac'
  if (/Linux/i.test(platform) || /Linux|X11/.test(ua)) return 'linux'
  return null
}
