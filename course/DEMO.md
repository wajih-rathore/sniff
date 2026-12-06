# Live demonstration script (about 8 minutes)

Every member presents one part and must be able to answer questions on all of it. The expected answers below come from
`data/eval/ask.jsonl` (synthetic documents, seed 7), and each question was answered correctly in the 3 Dec model-on run
(`eval/results/ai-local/ask.json`), so they are known before the demo.

## Before the slot (the day before)

1. On the demo laptop, install the latest release, start Sniff once (it downloads 54 MB of search and OCR models), and in
   Settings > AI download "This laptop" (Qwen3-1.7B, 1.4 GB) and switch it on.
2. Generate the documents: `cd backend && uv run python ../data/synth/generate.py --out ../data/synth/out --seed 7`.
   Add the folder `data/synth/out/test` in Settings > Add folder and let it finish (Overview shows the count; about an
   hour on a 4-core laptop). Do not index during the demo.
3. Open a terminal in `backend/` with the evaluation database ready, for re-running a metric on request:
   `uv run python ../eval/run_search.py` (seconds).
4. Claude Code with Sniff's MCP server connected (`docs/DEVELOPMENT.md`), with ID cards *not* allowed.
5. Have the public demo link and the GitHub repository open in a browser tab. The demo's address changes when its
   tunnel restarts; read the current one on the server with
   `sudo docker logs sniff-demo-tunnel 2>&1 | grep -o "https://[a-z0-9-]*\.trycloudflare\.com" | tail -1`
   (on 4 Dec: https://permits-modular-chancellor-charity.trycloudflare.com).

## 1. Finding (Ibraheem, 2 min)

- The problem in one sentence: the files are on the laptop, but scans and photos cannot be searched.
- Alt+Shift+Space opens Sniff from any app. Type `metro gas`: the results include bills that are phone photos. Space
  shows the page with the matched words outlined; Enter opens the file at that page.
- Type a meaning, not a word: `power bill March 2026` finds the electricity bill (search by meaning plus keywords).
- What happens underneath: files stay where they are; OCR reads images; passages are embedded; a changed file is read
  again within seconds (rename a file in Explorer and search again: same result, new path).

## 2. Knowing what each document is (Ali, 2 min)

- Overview (`/overview`): documents by type, upcoming expiries, values waiting for review.
- Open a utility bill: its type, provider, month, due date and amount, each linked to the page.
- **Failure case 1, a blurred photo.** Open Review facts (`/review`): a value read from a poor photo is not trusted. It
  is shown next to the crop of the page it came from, marked "Needs review", with the reason (for example "Found next
  to 'Deposit', not a 'Monthly Rent' label"). Correct it with C, or accept it with A. Only verified or approved values
  feed totals and reminders without a warning.

## 3. Asking (Wajih, 2.5 min)

Press Tab to ask.

| Question | Expected | What it shows |
|---|---|---|
| How much did we pay for electricity in 2026? | Rs. 98,766.32 | Computed by code from the bills; the sources are listed |
| How many electricity bills do we have for 2026? | 12 | A duplicate copy is counted once, and the answer says it left it out |
| When does Ali's national identity card expire? | 2017-03-05 or 2027-02-10 | Two cards disagree: both are shown and the user picks |
| Where did I buy the laptop? | Metro Electronics Mart | A written answer from the local model, citing the passage |
| **Failure case 2:** How much was our water bill? | No evidence found | There is no water bill: Sniff says so instead of guessing |

- Upcoming: the next ID card to expire. Preview the reminder, then approve it (Google Calendar or a .ics file).
  Nothing is added without the click.
- Claude Code: ask "How much did we pay for internet in 2026?" The agent calls Sniff's `ask` tool and gets the answer
  with sources (Rs. 42,439.81). Ask about an ID card: it is refused, because ID cards are not allowed for agents.

## 4. Evidence (any member, 1.5 min)

- One slide of results (paper Table III to VI). Offer to re-run a metric: `uv run python ../eval/run_search.py`.
- Model-call log: `GET /ai/log` (or `.sniff/model_calls.log`): prompt version, model, latency, tokens, cost $0.
- Safety: the prompt-injection result and the read-only public demo.

## Likely questions

- *Why not let the model add up the bills?* Small models get arithmetic wrong and can be talked into a different number
  by text inside a document. Code is exact; the model only fills a fixed query template.
- *What does "verified" mean?* The value was found on its page next to its label; 99.0% of verified values are correct
  on held-out documents.
- *What leaves the laptop?* Nothing by default. With a cloud model switched on, ID numbers are masked and Settings shows
  exactly what would be sent.
- *Why is the type classifier weaker than the keyword baseline on real receipts?* It abstains when unsure; with AI off the
  unsure documents stay unsorted and go to review. See the paper's limitations.
