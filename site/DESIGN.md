# Sniff site design rules

Read this before touching a page. Shared files (do not edit from a page): `src/index.css`, `src/components/{layout,logo,shot,download,bits}.tsx`, `src/components/ui/*`, `src/motion/`. If you need something they lack, build it inside your page file from these tokens.

**Direction.** Sniff finds and opens documents by what is in them, so nobody digs through folders, and shows the page an answer came from. Character: calm, exact, a little bookish. The page is light, like paper: off-white, near-black text, one grey ramp, light serif headlines, pill buttons, hairline section rules, and the product shown as a window on a coloured backdrop. The backdrops behind the screenshots and clips are the only colour on the page. The language (grey ramp, serif, pills, hairlines, window on a backdrop) is taken from macro.com, turned light. Never copy macro's words, layout or images. Light only: no dark theme, no toggle, no `prefers-color-scheme` rules.

## Colour (Tailwind names)

| Use | Class |
|---|---|
| Page | `bg-background` (#f7f7f5, off-white) |
| Raised surface: cards, code, the second button | `bg-card` (#fff) + `shadow-raised` (hairline + 1 px soft drop) |
| Subtle fill: inline code, hover, active tab | `bg-muted` (#ededea) |
| Text, primary / secondary / muted | `text-foreground` (#111113, 17:1) / `text-muted-foreground` (#52525a, 7.4:1) / `text-faint` (#686870, 5.1:1) |
| Hairline / strong hairline | `border-border` / `border-border-strong` (near-black at 10% / 18%) |
| Brand indigo as text, icon, line | `text-brand` (#4338ca, 7:1) |
| Brand indigo as fill (white text), focus ring, logo | `bg-brand-strong` (#4f46e5), rare |
| Highlighter (signature only) | `<Mark>` (amber #f8c630 at 60%: a pale yellow stroke, like a highlighter on paper) |

- Three text roles only. Body copy is `text-muted-foreground`; headings and key figures are `text-foreground`; meta, captions, table heads are `text-faint`. All three pass 4.5:1 on the page, on cards and on `bg-muted`.
- One accent, used rarely: brand indigo marks focus, a selected state or an icon that carries meaning. The main button is near-black with off-white text, not indigo. The second button is a white pill with a hairline.
- Depth comes from hairlines and white cards on the off-white page. Shadows are neutral (near-black, never coloured) and small: `shadow-raised` on cards, `shadow-window` on screenshot windows, `shadow-pop` on the sheet. Nothing else casts a shadow.
- No hue gradients on surfaces, no gradient text, no glows, no coloured shadows, no blur/backdrop-blur, no zebra rows. The `--tone-*` backdrops exist only inside `Frame` and behind the guide's keycaps; clips bring their own blue desk.

## Type

Families: **Newsreader** (display serif, light weight) for h1/h2 only; **IBM Plex Sans** for everything else (base weight 380, medium 500 for labels and buttons). Code: system mono (`font-mono`). No third family.

| Class | Size | Use |
|---|---|---|
| `type-display` | 44 → 72 px, serif 360 | the one h1 per page |
| `type-title` | 32 → 44 px, serif 380 | section h2 |
| `type-heading` | 20 px, sans 500 | h3, card and step titles |
| `type-lead` | 18 → 20 px | the paragraph under an h1/h2 (`text-muted-foreground`) |
| `type-body` | 16 px / 1.6 | running text |
| `type-small` | 14 px | nav, meta, table cells, captions |
| `type-micro` | 12 px, 500 | footer column heads, frame labels; sentence case |

- Never `text-[..px]`, never `font-semibold`/`font-bold`; hierarchy is size and colour. Weights: 380, 500 (600 never).
- Sentence case everywhere. No uppercase tracked labels, no italic for emphasis, no exclamation marks. Headlines and labels end without a full stop.
- Reading text lives in `max-w-column` (640). Numbers in tables and sizes get `tabular-nums`.

## Space and layout

- 4 px grid: Tailwind's spacing scale only (`p-4`, `gap-6`, `mt-10` ...). No `mt-[13px]`.
- Horizontal: `wrap` (1152 max, 20/32 px gutters). Inside it, `max-w-frame` (960) for screenshots, `max-w-column` (640) for text. Left-align headings and text; centre nothing but a one-line closing CTA.
- Vertical rhythm per section: `py-20 sm:py-28`; sections are separated by a hairline: `border-t border-border` on each section after the first.
- Inside a section: h2 → lead `mt-5`; lead → visual or list `mt-10`/`mt-12`; between items in a list `gap-8`/`gap-10`; label → its own item 8, group → group 24+.
- Radii: buttons `rounded-full`; kbd/code/tags `rounded-sm` (6); notes, inputs, menus `rounded-lg` (10); frames and big panels `rounded-2xl` (16). Nested radius = outer minus padding.

## Section patterns

- **Hero** (Home only): `type-display` h1 left-aligned, `type-lead` (max-w-column), one primary `DownloadButton` + at most one secondary button, a `type-small text-faint` meta line, then the `open` `Clip` under it at `max-w-frame`. See `src/pages/home.tsx`.
- **Page header** (other pages): `<PageHeader title="..."> lead </PageHeader>` from layout. Do not build your own.
- **Feature**: h2 + lead in the column, then one `Frame` or `Clip` below, then optional small text links right-aligned under it (`type-small`, underlined). One screenshot or clip per feature; alternate tones only when two frames are adjacent.
- **Split**: `grid gap-12 lg:grid-cols-[5fr_7fr] lg:items-center` — text on one side, a `Frame` or a list on the other. Use for privacy/settings style sections. Not more than one split in a row.
- **List of facts**: `ul` with `divide-y divide-border border-y border-border`, rows `py-4 type-body`, an optional 16 px lucide icon in `text-faint` in a fixed-width column. Not cards.
- **Table**: `ui/table` as is; it is hairline rows, faint heads, first column in foreground. Wrap in `overflow-x-auto` (built in). No card around it unless it sits next to other cards.
- **FAQ**: `ui/accordion` with `type="multiple"`; it draws the hairlines. Answers are `type-body text-muted-foreground`, max 640.
- **Steps**: `Steps`/`Step` from bits (ringed numbers), or a numbered `ol` grid; no coloured number chips.
- **Notes**: `ui/alert` for one-off warnings (e.g. first-start security prompt). Not more than one per screen.
- **Tabs**: `ui/tabs` default (segmented pill) for choosing an OS; `variant="line"` for in-page sub-views.
- Avoid: rows of equal cards with an icon chip on top (the AI template look), pill-badge rows, emoji, stat strips with invented numbers.

## Screenshots

Always through `Frame` from `@/components/shot`:

```tsx
<Frame shot={shots.answer} tone="blue" label={<><Sigma aria-hidden="true" />Answers</>} alt="..." />
```

- The window sits 24/48 px in from the top and sides on a `tone` backdrop (`blue` default = Sniff's desktop; `indigo`, `sand`, `sage` to tell adjacent sections apart) and runs into the bottom edge. Frame radius 16.
- `rise` (default on) lets the window drift up 48 px into place as the frame scrolls in. Set `rise={false}` above the fold.
- `label` is optional, short (one or two words + one 14 px icon), drawn as a small white chip. Alt text says what the screenshot shows, in words.
- Do not scale screenshots above 1x (880 px window); `max-w-frame` keeps that. Do not crop text inside the window, do not float screenshots over each other.

## Clips

Screen recordings of the same demo live in `src/assets/clips/<name>.{webm,mp4,webp}` (webp = poster) and are listed in `clips` in `@/components/shot`: `open` (“passport” finds a phone photo, Space, Enter), `find` (the Q2 report from last year), `search` (“laptop”), `ask` (passport expiry), `total` (electricity this year, two copies disagree), `review` (correct and accept).

```tsx
<Clip clip={clips.search} alt="Typing laptop in Sniff: the receipt, the warranty card and the insurance policy come up..." />
```

- A recording already shows the window on Sniff's blue desk, so `Clip` gives it only the 16 px corners: no second backdrop, label or rise.
- It plays muted and looping only while at least a quarter of it is on screen, and pauses when it leaves. A “Pause clip” button sits under it, right-aligned (moving content needs a way to stop it). With reduced motion it is the poster image only, with no button.
- `alt` describes what happens in the clip; each entry's `still` describes the poster, used as the alt text with reduced motion. Change both when a clip is re-recorded.
- Use a clip where the motion is the point (typing, preview, picking a value); stills elsewhere. At most 4 clips on a page; Home has `open`, `find`, `search`, `total`. `Video` is the bare player, for the guide's sticky screen.

## Motion vocabulary (`@/motion`)

All helpers run only when `prefers-reduced-motion` is not `reduce`; with reduce, content is simply there. Content is never hidden by CSS; GSAP hides it in a layout effect right before animating it. Only transform and opacity move. Everything is cleaned up on unmount.

| Helper | For | Feel |
|---|---|---|
| `useTextReveal(ref, { load?, delay?, by? })` | the h1 (load) or one h2 per section (scroll) | lines rise out of a mask, 1 s, 0.1 s stagger |
| `useReveal(ref, { load?, delay?, y?, stagger? })` | everything else that enters: leads, lists, frames | fade + rise 24 px, 0.8 s, 0.08 s stagger |
| `useParallax(ref, { amount? })` | only the window in a Frame (Frame does it) | scrubbed rise of 48 px |
| `<Mark>` | the signature: one short phrase per page | a highlighter stroke draws left to right |
| `motion`, `gsap`, `ScrollTrigger` | anything custom | use `motion.ease` and the durations |

- `useReveal` animates the children marked `data-reveal` inside the ref, else the ref itself. Put the ref on a section wrapper and `data-reveal` on its blocks (lead, list, frame wrapper). Items enter as they reach 88% of the viewport, grouped and staggered.
- Load sequence: h1 `useTextReveal(load)`, then the rest `useReveal(load, delay 0.35)`. Nothing else on load.
- Durations: hover/press 160 ms (`duration-(--dur-fast)`), menus/sheet/accordion 240 ms, reveals 800 ms, headline 1 s. One curve: `ease-out` (CSS) = `power4.out` (GSAP).
- Hover: colour or surface step only. Press: `active:scale-[0.98]` (buttons have it). No hover lift, no hover scale on cards, no magnetic buttons, no cursor followers.
- Never animate: nav, header, footer, body text inside tables/FAQ answers, anything looping (no pulse, shimmer, floating), width/height/top/left/margins, blur. Recorded clips are content, not decoration; they follow the rules under Clips.
- `<Mark>` is for 2 to 5 words that do not wrap, outside any `useTextReveal` heading. Once per page.
- Want a pinned or scrubbed scene? Build it in your page with `gsap`/`ScrollTrigger` inside `useMotion(ref, fn)` so the reduced-motion and cleanup rules hold. Keep it to one per page.

## Logo

`<Logo />` (mark + "Sniff") and `<LogoMark />` from `@/components/logo`. The mark is an original hound's head in profile, nose raised, sniffing: the head in the text colour (near-black), indigo ear and nose, eye cut in the page colour. Do not recolour it, add effects, or put it on a tile (the favicon is the only tiled version: off-white head on a dark tile, so it reads in light and dark browser tabs). Minimum 16 px.

## Gotchas

- `useTextReveal` rewrites the heading's DOM (SplitText). Use it only on headings with static plain text: no `<Mark>`, links or state-driven text inside.
- Each hook needs its own `useRef` on a real element that is always rendered (not inside a closed tab or accordion).
- Hiding happens in a layout effect, so there is no flash; but anything you hide yourself with CSS (`opacity-0`) stays hidden without JS or with reduced motion. Never do that.
- Layout that grows after load (opening tabs/accordions) shifts scroll positions; reveals still fire (they also fire on leave), so do not add refresh calls.
- The header is shared: desktop shows logo (Home), Guide, Privacy, FAQ, GitHub and a Download button; the phone menu lists every page. Pages do not add their own nav.

## Do / don't

- Do: say what Sniff does in plain words, use facts already on the site, show the real app.
- Examples follow the demo data in the screenshots and clips: Alex Morgan, US dollars, and fictional brands (Brightline Energy bills, a Northwind Electronics laptop receipt and warranty card, a Harbor Insurance policy, a Lumen Labs offer letter, a tenancy agreement at 12 Elm Street). Lead with what is inside, not the file name, and no digging through folders: type “passport” and the passport comes up, even when it is a phone photo called IMG_2231.jpg; “laptop” finds the receipt, the warranty card and the insurance policy; “find the Q2 report from last year” finds the 2025 report. Work files are found by name and text only: sorting, details and Review are for personal papers.
- Do: keep one primary action per view; links in text are underlined (`.content a` does it).
- Don't: invent numbers, testimonials or features; add new colours, fonts, shadows or radii; use `bg-white`/`bg-black`/`text-white`/`text-black`/`indigo-*`/`#hex`/`rgb()` in pages. Tint with tokens (`bg-foreground/[.025]`, `decoration-foreground/30`).
- Don't: put images or text on gradients, or icons in coloured chips.

## Example section

```tsx
import { useRef } from 'react'
import { Frame, shots } from '@/components/shot'
import { useReveal, useTextReveal } from '@/motion'

function Answers() {
  const title = useRef<HTMLHeadingElement>(null)
  const body = useRef<HTMLDivElement>(null)
  useTextReveal(title)
  useReveal(body)
  return (
    <section aria-labelledby="answers" className="border-t border-border py-20 sm:py-28">
      <div ref={body} className="wrap">
        <div className="mx-auto max-w-frame">
          <h2 id="answers" ref={title} className="max-w-column type-title">Answers worked out by code, with the page</h2>
          <p data-reveal className="mt-5 max-w-column type-lead text-muted-foreground">
            Totals, dates and counts are calculated from your documents, not guessed.
          </p>
          <div data-reveal className="mt-12">
            <Frame shot={shots.answer} tone="indigo" alt="An answer in Sniff: 12 Feb 2027, from the ID card, page 1." />
          </div>
        </div>
      </div>
    </section>
  )
}
```
