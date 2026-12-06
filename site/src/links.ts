const base = import.meta.env.BASE_URL // '/sniff/' on GitHub Pages

export const page = {
  home: base,
  install: `${base}install.html`,
  guide: `${base}guide.html`,
  privacy: `${base}privacy.html`,
  faq: `${base}faq.html`,
}
export type Page = keyof typeof page

export const repo = 'https://github.com/wajih-rathore/sniff'
export const issues = `${repo}/issues`
export const doc = (name: string) => `${repo}/blob/course/a4/docs/${name}`
export const docs = ['ARCHITECTURE.md', 'AI_CARD.md', 'EVAL.md', 'PLATFORM_TESTS.md', 'RUNBOOK.md', 'INSTALL.md']
