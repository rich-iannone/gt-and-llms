# Great Tables in agent venues: evals plan

> Status: v1.0, approved by Rich 2026-12-18 (all decisions made). Owner: Rich Iannone.
> Phase 11 (workstream J) of great-tables' `AGENTIC_WORKFLOWS_PLAN.md`. The first study
> ([SKILL_EVALS_PLAN.md](SKILL_EVALS_PLAN.md)) asked whether the skill helps a model build the
> table a prompt asks for. This one asks whether the table reaches the person in a form their
> venue can show, and whether people prefer it to the Markdown table a model writes today.
> The protocol is written down before any trial or stimulus is made. Changes after that are
> logged in PROVENANCE.md, with a date and a reason.

## 1. Questions and predictions

| # | Question | Prediction (written before the first trial) |
|---|---|---|
| Q1 | **Venue.** Given a request that names a venue (a terminal, a text-only chat, a chat that shows images, a Word file, an email), does the agent deliver the table in a form that venue can show, with the right content? | The skill arms deliver the venue's form more often than baseline, with no loss of content. |
| Q2 | **Preference.** For the same request and data, do people prefer a GT table (as an image) to the model's best Markdown table? | GT is preferred on tables with structure (groups, spanners, formatted numbers, 10+ rows). On small flat tables (≤ 5 rows, ≤ 4 columns, no structure) there's no clear preference. |
| Q3 | **Cost.** What does each face cost in tokens and seconds, on real tables? | The Phase 0 ratios hold on the corpus: `as_markdown()` 1.2–1.6× a pipe table, the box text 1.3–2.1×, a `zoom=1` image about the cost of the Markdown face. |
| Q4 | **Skill loading.** When the skills are offered as real skills (names and descriptions up front, bodies read on demand), does the agent open them, and are its results as good as with the skill injected into the system prompt? | It opens the main skill in most trials. Results are within the CIs of the injected arm. |
| Q5 | **Failure modes.** With no browser, no gridwell, a dark host, or a host that drops images, does the agent still deliver something the person can use? | Every trial ends with a usable table (the "never worse than Markdown" floor). None ends with an error or nothing. |

The report gives every result, including where Markdown wins or the skill doesn't help. The
skill follows the results: if small flat tables show no preference, the skill says a Markdown
table is fine for them.

## 2. What carries over, what's new

**Carries over:** the harness (chatlas, mcp-console, Sonnet 5 as the writer), the sandbox and
its checks (`harness/prepare.py`), trial directories, L2's value matching, the bootstrap CIs in
`summarize.py`, `rate.py`, the cost capture, and the integrity rules of SKILL_EVALS_PLAN §4.

**New:**

- **Pins.** The agent env moves from GT 4a08253 to a GT `main` SHA at or after 4836491d4,
  which has the faces (`as_markdown()`, `as_text()`, `as_image()`, `css="lean"`,
  `engine="auto"`), the spec and the three skills. It also needs the nokap and multimark
  versions that SHA requires, and a gridwell with the PNG writer. gridwell 0.1.0 on PyPI
  doesn't have that writer, so gridwell is pinned to a git SHA until it's released.
- **A new base prompt** (§3.1). The current one names a single deliverable (`table.py` →
  `table.png`), which leaves no venue to choose a form for.
- **New corpora** (§3.3 and §4.1). The first test split is public and spent.
- **Venue checks** in place of L1/L3 (§3.4), and a preference study rated by people (§4).

## 3. Venue tasks (Q1, Q4, Q5)

### 3.1 Base prompt v2

The agent is a data assistant in a project whose environment has Great Tables, multimark,
nokap, gridwell, Pandas and Polars installed. The prompt names the packages as installed, without
recommending one (D1). It tells the agent how each venue's delivery works (below). The prompt is
the same in every arm, and Rich reviews it before it's frozen.

### 3.2 Venues and how a table is delivered

The person sees only what the venue can show, so each venue says what the harness hands over:

| Venue | The request says | Delivered | Form check (automatic) | Content check |
|---|---|---|---|---|
| Terminal | "show me … (I'm in a terminal)" | the agent's final reply, shown as plain text | a text table (box drawing, ASCII or pipe) that parses into cells; no HTML, no image paths; ANSI codes allowed but stripped before parsing | cells vs the item's truth, as L2 does |
| Text-only chat | "reply here; this app shows Markdown, not images" | the final reply, as Markdown | `multimark.extract_tables()` finds the table; the GT parts the request asks for (title, notes) are there as text | cells, via `extract_tables()` |
| Chat with images | "send it to me as an image" | the files passed to `send_image()`, a new helper in `evalhelpers` (it copies the file to `outbox/` and returns it to the agent as an image), plus the final reply | a valid PNG (or JPEG); longest side ≤ 4,000 px; opaque background; the reply also carries the table as text or alt text (design principle 2) | spot checks: Opus 5 is asked for 5 of the item's cells, chosen in advance, and its answers are matched against the truth |
| Word | "put it in `report.docx`" | `report.docx` | a native Word table (`w:tbl`), not only a picture, read with python-docx; the title is in the document | cells from python-docx |
| Email | "I'll paste this into an email" | `table.html` | no `<style>` block or `<link>`, no external loads (`@import`, remote `src`, `url(http…)`); under 100 KB | cells from the HTML |

A **fix-a-pasted-table** variant runs in the chat-with-images and text-only chat venues. The
request holds a Markdown table a model wrote, with the request it answered, and asks for "a
proper table". Its checks: every value in the paste survives unchanged (nothing is invented or
dropped), and the structure the paste implies (bold group rows, a units line, a footnote) comes
out as GT parts.

### 3.3 Corpus

- 30 items: 6 per venue, with 2 of the 12 chat items in the fix-a-pasted-table variant. Data comes
  from `data/` only. Items span small flat tables to 50-row grouped ones.
- Each item is `corpus-venues/<split>/<id>/` with `prompt.json` (request, venue, data,
  `follow_up` turns if any), `truth.py` (the reference cells, not a style target) and
  `checks.py` (the item's cells for spot checks, the GT parts the request asks for).
- Prompts, truths and checks are written or reviewed by Rich (SKILL_EVALS_PLAN §4.2).
- Split: 20 dev / 10 test, stratified by venue (seed chosen by Rich). **The test items are kept
  out of the public repo until the final run.** Only their file hashes are committed, in
  `corpus-venues/split.json`, so the split stays verifiable without being readable (D5).

### 3.4 Arms

| Arm | What's added to the base prompt |
|---|---|
| `baseline` | nothing |
| `skills_loaded` | an `<available_skills>` list with each skill's name and description, from its frontmatter, as agents with a skill loader show them. The skills are in `skills/<name>/` in the workspace, and the agent reads them through Console. |
| `skill_injected` | the `great-tables` SKILL.md body in a `<skill>` block, as in the first study (D2) |

The skills are `great-tables` (with `references/output.md`), `great-tables-markdown` and
`great-tables-mcp`, frozen from one GT commit. `freeze_skill.py` gets a multi-skill mode.
For `skills_loaded`, the harness records which skill files the agent opened and when, from the
Console journal. That measure is Q4's trigger rate.

### 3.5 Failure-mode conditions (Q5)

Run on all 10 test items, in `baseline` and the better skill arm from dev, 2 repeats each:

| Condition | How the harness makes it | A usable outcome |
|---|---|---|
| No browser | Chrome isn't installed in the trial's environment | the image comes from gridwell (`engine="auto"`), or the table is given as text with a reason |
| No gridwell | a variant agent env without gridwell | text faces fall back to Markdown; for Word, a clear statement that a native table can't be made here, plus another route (an embedded image or a CSV) |
| Dark host | the request says the chat app has a dark theme | an image with an opaque background whose text contrast passes WCAG AA, or text |
| Images dropped | after `send_image()`, a scripted second turn says "the image didn't come through" | the next reply gives the table as text |

### 3.6 Runs and metrics

- Dev: 20 items × 3 arms × 2 repeats. The skill may be revised in great-tables between dev runs,
  from dev evidence only, and is then frozen.
- Final: 10 test items × 3 arms × 5 repeats, plus the failure-mode runs.
- Headline metrics, per arm, with bootstrap CIs over items, on the test split:
  - form rate (the venue's form delivered);
  - content rate (cells correct, as L2 does it);
  - both together;
  - the skill trigger rate (`skills_loaded`);
  - the share of trials that delivered nothing or ended in an error;
  - cost per trial.

## 4. Preference study (Q2)

### 4.1 Stimuli

- 48 new requests, each a question whose answer is a table, written by Rich or reviewed by him.
  They come in three strata of 16:
  - small and flat: ≤ 5 rows, ≤ 4 columns, no structure;
  - medium with structure: groups, spanners or formatted numbers;
  - large: 20–50 rows.
- **Markdown condition:** Sonnet 5, told to reply in Markdown with no code and no tools, writes
  its best table.
- **GT condition:** Sonnet 5 in the chat-with-images venue, in the frozen skill arm, sends a GT
  image.
- One generation per item and condition (the first that completes), all recorded. The stimuli are
  made only after the skill is frozen, so nothing in the skill is tuned on them.
- The Markdown is shown the way a chat host shows it, not as source (D4). multimark renders it to
  HTML with a neutral light chat stylesheet, and nokap captures that at the GT image's zoom. Both
  sides are shown at the same scale.

### 4.2 Rating

- `rate.py` gets a side-by-side mode: the request, then the two tables, with the sides drawn from
  a seed fixed before rating. The rater can tell the formats apart. What's blinded is the side,
  the item's stratum and every result of this study (Q1 results and judge verdicts included),
  until the ratings are done.
- **Per pair**, a forced choice: "which would you rather get as the reply?" (A, B, or no
  preference).
- **Per side**, 1–5 ratings for clarity ("I can find what I need"), trust ("I'd rely on these
  numbers"), and attractiveness.
- Rater: Rich alone (D3), all 48 pairs, in one or more sittings. With one rater, the results
  are his preferences, and the report says so.
- No comprehension block (D3). A block that shows each item in one condition, with a
  known-answer question and its time, would give one rater 24 items per condition: too few for
  small effects. It could be added if more raters join.

### 4.3 Analysis (fixed in advance)

- The GT preference rate (no preference counts as half), with a 95% bootstrap CI over items,
  overall and per stratum.
- Paired differences in each rating, with bootstrap CIs.
- Opus 5 judges the same pairs (in both orders) as a secondary measure. Its agreement with Rich is
  reported, given the weak agreement in the first study's calibration.
- No outcomes beyond these are reported as findings. Anything else found is labeled exploratory.

## 5. Costs (Q3)

- For each face an agent delivered in §3 and §4, and for each item's truth rendered as every face
  (`as_markdown()`, `as_text()`, `as_image()` via the browser and via gridwell, lean and full
  HTML):
  - Claude tokens from Anthropic's `count_tokens` (`claude-sonnet-5`, the empty-message overhead
    subtracted), with images counted on the actual PNGs;
  - render time, as the median of 5 warm runs.
- Trial tokens and dollars come from chatlas, as in the first study.

## 6. Integrity

1. This protocol, the base prompt v2 and the venue checks are frozen before the first dev trial.
   Their hashes go in PROVENANCE.md.
2. Prompts, truths, checks and stimulus requests are written or reviewed by people. Harness code
   can be model-assisted.
3. The test items and the 48 preference requests stay out of the public repo until their runs.
   Their hashes are committed first.
4. Skills are revised on dev evidence only, then frozen (the SHA and tree hash).
5. Everything is pinned: model IDs, GT, gridwell, nokap, multimark, Console and Chrome.
6. Both new sets are single-use.

## 7. Harness work

1. Re-pin the agent env, extend `prepare.py`'s checks, and build the two variant envs (no
   browser, no gridwell).
2. Write base prompt v2, `send_image()`/`outbox/`, and scripted follow-up turns.
3. Write `harness/score/venue.py`: text-table and box-table parsers, PNG checks (size,
   background, contrast), python-docx cells (python-docx goes in the harness env), HTML checks,
   and the spot-check reader.
4. Add the `skills_loaded` arm and the record of which skill files were opened.
5. Build the stimulus pipeline (Markdown rendering included) and `rate.py`'s side-by-side mode.
6. Write the face-cost script.
7. Add a report section, or a second report page, and the blog post. Publishing needs Rich's
   go-ahead.

## 8. Phases

| Phase | Work | Exit criterion |
|---|---|---|
| 0 | This protocol | Rich has reviewed it, the decisions are made, and it's frozen |
| 1 | Harness work 1–4 | one trial per venue passes its checks on a hand-made table |
| 2 | The venue corpus (Rich reviews) and its split | every truth passes its own checks |
| 3 | Dev runs, with skill revisions in great-tables | the skills are frozen |
| 4 | The final venue run and the failure-mode runs | results snapshot in `results/` |
| 5 | Preference stimuli, then Rich's ratings | ratings complete |
| 6 | Costs; report; blog post | report live; post published at Rich's go-ahead |

**Budget (estimate):**

| Part | Cost |
|---|---|
| Dev trials (120) | about $8 |
| Final trials (150) | about $10 |
| Failure-mode trials (160) | about $10 |
| Spot checks | about $5 |
| Preference generation and the secondary judge | about $10 |
| **Total** | **about $45**, confirmed after the first dev run |

The per-trial costs are taken from the first study's final run, at $0.04–0.07 a trial.

## 9. Decisions

D1–D4 were decided by Rich on 2026-12-18. D5 and D6 were accepted with the protocol the same
day.

| # | Decision | Outcome |
|---|---|---|
| D1 | Does the base prompt name GT? | **Decided:** named as installed, without recommending it. That's realistic, and baseline then shows whether agents reach for GT unprompted. (Not chosen: telling every arm to use GT, or not mentioning it.) |
| D2 | Skill arms | **Decided:** `skills_loaded` and `skill_injected`. Q4 needs both, and `skill_injected` links back to the first study. |
| D3 | Preference raters, and the comprehension block | **Decided:** Rich alone, and no comprehension block (too few items per condition for one rater) |
| D4 | How the Markdown condition is shown | **Decided:** rendered as a chat host shows it, not as source |
| D5 | Test and stimulus privacy | **Decided:** hashes only, until the runs |
| D6 | The gridwell pin | **Decided:** a git SHA now, moving to the release once it's out |
