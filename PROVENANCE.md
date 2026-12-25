# Provenance

Who wrote what, and when (plan §4). Skill text was to be written by Rich without model
assistance; since 2026-11-30 the `rich` and `drafted` skills are both model-assisted, and no skill
text draws on `corpus/test/`. Prompts, assertions and ground truths are human-authored or human-reviewed. Harness code can
be model-assisted.

## Skills

| Arm | Version (SHA + tree sha256) | Author | Date | Notes |
|---|---|---|---|---|
| rich | posit-dev/great-tables@8ae30f8, `skills/great-tables/`; tree sha256 `d712ef6bbe0571e9a8614155b89305ccff1984c3b4871a8ff7f2a08994e04291` | Rich Iannone, with model assistance (Claude Opus 5) | 2026-12-01 (commit); frozen 2026-12-01 | copied unchanged by `harness/freeze_skill.py`. Written from Rich's January `feat-claude-skill` SKILL.md, table-design principles, the GT docs, the drafted skill and dev-split evidence; `corpus/test/` not read |
| drafted | `arms/drafted/skill/` (uncommitted at sign-off; base 5eaa1d7); tree sha256 `3ef8ab84496b294e583c3c85f588f26a3cc048d91604c10de2fb832fdd7afd88` | Model-drafted (Claude Opus 5), reviewed by Rich (signed off 2026-11-30) | 2026-11-30 | Written as an exception to §4.1 as it then stood; now the frozen v1 kept for comparison with `rich`. Drafted from the prose skill, Rich's January `feat-claude-skill` SKILL.md and dev-split evidence from `runs/pilot-20261116` only (GT API errors, L1/L2 misses, judge rationales, Rich's calibration notes); `corpus/test/` not read. Files: `SKILL.md`, plus on-demand `references/api.md` (methods by task) and `references/examples.md` (six complete scripts on made-up inline data; ASCII-only, since the agent's Python has an ASCII locale). Each API claim was run against the pinned GT and every example script renders; `check_skill.py`: 0 problems |
| prose | HrudithL/gt-skill@d1ed4e6, `.claude/skills/great-tables/`; tree sha256 `978f0dd97f92f9eff94231c31bd0465a649b260531d37038f5a913fa63a5a2e9` | Hrudith L. (HrudithL/gt-skill) | 2026-08-14 (commit); ported 2026-11-16 | ported unchanged (`diff -r` against the source is clean); MIT licence in `arms/prose/LICENSE` |
| venues/great-tables | posit-dev/great-tables@8075c8e, `skills/great-tables/`; tree sha256 `705f36fde42f314bbf7b775061da308e52cded0b976c9186b007738b29dda801` | Rich Iannone, with model assistance (Claude Opus 5) | 2026-12-18 (commit); frozen 2026-12-18 | the venue study's (VENUE_EVALS_PLAN.md §3.4); copied unchanged by `harness/freeze_skill.py --venues`; revised on the venue dev split only |
| venues/great-tables-markdown | posit-dev/great-tables@8075c8e, `skills/great-tables-markdown/`; tree sha256 `f912f83f73eff4c24633fd738eb9b069707cdc8382655188dbcb0086d76af0fd` | Rich Iannone, with model assistance (Claude Opus 5) | 2026-12-18 (commit); frozen 2026-12-18 | the venue study's (VENUE_EVALS_PLAN.md §3.4); copied unchanged by `harness/freeze_skill.py --venues`; revised on the venue dev split only |
| venues/great-tables-mcp | posit-dev/great-tables@8075c8e, `skills/great-tables-mcp/`; tree sha256 `8a0959d81a8e31b97e83cf697224a862df8ac935abf848ead62e5e934397a0df` | Rich Iannone, with model assistance (Claude Opus 5) | 2026-12-18 (commit); frozen 2026-12-18 | the venue study's (VENUE_EVALS_PLAN.md §3.4); copied unchanged by `harness/freeze_skill.py --venues`; revised on the venue dev split only |

## Corpus

Items are named by id; their split directory changes when `harness/split.py` runs, and
`corpus/split.json` then records each item's files by hash. Each `prompt.json` has a `source`
field, and each `truth.py` starts with a header saying where it came from.

| Items | Prompt | `truth.py` | `intent.py` | Reviewed by Rich |
|---|---|---|---|---|
| api_latency, tech_salaries, github_repos (spec) | Rich, 2025 (`archive/2025-llms-txt/eval_dataset_no_docs.jsonl`), copied verbatim 2026-11-05 | Model-drafted 2026-11-05 | Model-drafted 2026-11-16 | prompts: yes (original author); truths: yes, 2026-11-05; `intent.py`: yes, 2026-11-16 |
| The 20 gt-skill items (intent) | Hrudith L., HrudithL/gt-skill@d1ed4e6, verbatim | gt-skill's ground truths, ported by `harness/port_gt_skill.py` (data path and `gt_tbl` only) | Model-drafted 2026-11-16; row counts, grouping and sorts from each truth's `REQUIRED_INSTRUCTIONS` (Hrudith L.) | prompts and truths: yes, 2026-11-05; `intent.py`: yes, 2026-11-16 |
| The 13 proposed items (`source: proposed …`) | Model-drafted 2026-11-05 | Model-drafted 2026-11-05 | Model-drafted 2026-11-16 | prompts and truths: yes, 2026-11-05; `intent.py`: yes, 2026-11-16 |

gt-skill's 4 airquality/islands items aren't ported (plan §7). The datasets come from GT
0.22.0 (`harness/export_data.py`); the 8 that gt-skill's truths use are byte-identical to the
pinned GT's, so the ported truths' values and source notes still hold. Since the re-pin to
4a08253 (2026-11-30) one exception: GT now keeps Namibia's `country_code_2` as `"NA"`
(210176b) where `data/countrypops.csv` has it empty (63 rows, nothing else differs); every
truth still passes on the CSV as it is.

## Harness text

| Item | Origin | Reviewed by Rich |
|---|---|---|
| `arms/base_prompt.md` | Model-drafted for the Phase 0 spike (2026-10-30), unchanged since | yes, 2026-11-05 ("The system prompt looks good") |
| `arms/base_prompt_norender.md` (the ablation's prompt) | Model-drafted 2026-12-14 from `base_prompt.md`, with the render-helper sentences replaced by "Images can't be shown in this session." The harness also replaces any image in a tool result with a text note (`harness/trial.py`) | yes, 2026-12-14, as written |
| Skill/docs wrapper sentences in `harness/arms.py` | Model-drafted, 2026-11-05 | yes, 2026-11-05 |
| The judge's rubric and instructions (`judge/rubric.md`, `absolute.md`, `pairwise.md`) | Model-drafted 2026-11-05 from plan §6, with gt-skill's `runner/judge_rubric.py` as a reference for format. Frozen as reviewed: sha256 `rubric.md` `789ad57a9e70820512414fe1cb6360b784035cbee84e497168243c9a175684d4`, `absolute.md` `5e9a85c023685fdbe14b1c6e4cbd2d0321eda8a013f3d3c78b340eeac34d3d06`, `pairwise.md` `47164e47965353cc6fa2d5473dbc351bf6148eb327ecfc7e17932f4c7bb31552` | yes, 2026-11-30, unchanged (read in full; signed off after calibration, plan Phase 4) |

## Harness code

Model-assisted (allowed by §4): `harness/` (including `score/`, the L1 assertion library),
`tests/`, `console/agent_site/`.

## Venue study

The second study ([VENUE_EVALS_PLAN.md](VENUE_EVALS_PLAN.md)). Its protocol was frozen before
any trial or stimulus was made; later edits to the plan are status notes, and any change to
the protocol is logged here with a date and a reason.

| Item | Origin | Reviewed by Rich |
|---|---|---|
| `VENUE_EVALS_PLAN.md` v1.0 (the protocol); sha256 `aaa1c1e4e21091bfa690fff4f157b372869486c2777259501c5f0cc753d70a36` | Model-drafted (Claude Opus 5) 2026-12-18; decisions D1–D4 by Rich, D5–D6 accepted with the protocol | yes, 2026-12-18 ("Looks good to me"); frozen 2026-12-18 |
| `arms/venues/base_prompt.md` (base prompt v2, §3.1) | Model-drafted 2026-12-18 from `arms/base_prompt.md`: names the installed packages without recommending one (D1), and says how a file and an image reach the person | yes, 2026-12-18 ("everything else looks good to me"); frozen 2026-12-18, before the first dev trial: sha256 `68caa52b387f95d01fa8a26d04d2f8479c1dea9078244c097631b41ba6bc87dc` |
| The skill text around the arms' skills in `harness/venue/arms.py` (`_LOADED`, the `<available_skills>` list; `_INJECTED`, the first study's wrapper) | Model-drafted 2026-12-18; `_INJECTED` is the first study's, reviewed 2026-11-05 | yes, 2026-12-18 ("everything else looks good to me") |
| The conditions' harness text in `harness/venue/conditions.py` (`DARK_HOST`, `IMAGES_DROPPED`) | Model-drafted 2026-12-18 | yes, 2026-12-18 ("everything else looks good to me") |
| The venue checks (`harness/score/venue.py`) and the spot-check prompt in it | Model-drafted 2026-12-18 (harness code); listed here because §6.1 freezes them with the base prompt | yes, 2026-12-18 ("everything else looks good to me"); frozen 2026-12-18 with the fix-paste check below, before the first dev trial: sha256 `e1a449778b93c9bb2df93156debc64de376c0f2fa6fdbc320db0ae882c2b30f9`; changed 2026-12-18 after the first, second and fourth dev runs (see the protocol changes below) |
| `corpus-venues/examples/` (5 hand-made items, one per venue; the harness's own check, never in a dev or test set) | Model-drafted 2026-12-18; `ex_email_pizza`'s prompt names the four types since its first trial, which tabulated the 32 pizza names (the data has `name` and `type`) | yes, 2026-12-18 ("everything else looks good to me") |
| The fix-paste check in `harness/score/venue.py` (`values_kept`: every number in the paste, and no others, in the reply's table) | Model-drafted 2026-12-18 (harness code), after the review above | yes, 2026-12-18, at the freeze ("Reviewed, freeze it") |
| The venue corpus (30 items: 6 per venue, `ct_fix_paste_towny` and `ci_fix_paste_gtcars_uk` in the fix-paste variant; 20 in `corpus-venues/dev/`, 10 in the gitignored `corpus-venues/test/`) | Model-drafted 2026-12-18 (Claude Opus 5): prompts, truths and checks, from `data/` only; every truth passes its own checks (`harness/venue/check_items.py unsplit --spot`) | yes, 2026-12-18 ("Reviewed, all good"), before the split |
| The venue split (`harness/venue/split.py`: 4 dev / 2 test per venue) | Model-drafted 2026-12-18 (harness code); applied 2026-12-18 with Rich's seed, 20261218, chosen after his review of the corpus; `corpus-venues/split.json` sha256 `1b82b9816731bf93fb6855315cbbb82911a823f679da1ce545069126e3dde631` | not yet |
| The preference study's 48 requests (§4.1; 16 per stratum, in the gitignored `corpus-preference/items/`, made by its `make.py`, sha256 `01c07658587ff10e46d6c0157e94718801645cb470051158bc93cc508c2b145b`) | Model-drafted 2026-12-24 (Claude Opus 5): the questions and their data extracts, from `data/` only; `harness/venue/preference.py check`: 0 problems. Each item's hash (its message as sent) is in `corpus-preference/hashes.json`, sha256 `02c5d9686f42a7d54ef64f89b03eeb06162c7ceeb7a14438e5b994bdce923fc8`, committed before any stimulus was made (D5) | yes, 2026-12-24 ("Everything looks good to me"), every message read in full |
| The preference study's harness text in `harness/venue/stimuli.py`: `GT_VENUE` (added to the end of `skill_injected`'s system prompt for the GT condition), `MARKDOWN` (the Markdown condition's system prompt) and `RUBRIC` (the rating page's question and scales) | Model-drafted 2026-12-24 | yes, 2026-12-24 ("everything looks good to me"), as written; frozen before any stimulus was made: sha256 `GT_VENUE` `8a1c76d2c6a3d5e5833d2f321b3dbd2324412c6b62421d30d6abc6a95156e299`, `MARKDOWN` `1b22f5361a2798540b347218b01a959adbb9f4170b97f13d5a15a1c2df889423`, `RUBRIC` `1ccb3ec0732514ab1b962ddb47cd08588f02f355e435a00d7d93dbeef02ccb98`; the GT condition's arm hash (`skill_injected` with `GT_VENUE`) is `8e1b01627120cdfb687cabccba2d3f61063c7fc95cb2b2c073ffca57d84e59d4` |
| The preference study's judge instructions (`judge/preference.md`, the secondary judge of §4.3; `harness/venue/preference_judge.py`) | Model-drafted 2026-12-25, after the ratings were done, from `RUBRIC` and `judge/pairwise.md`: the rater's question and three ratings, answered with a verdict only; sha256 `58fb2ed4cea45b351c7f61b67db3c73352295038d49dd9f75a474fe663ded13e` | yes, 2026-12-25 ("Approved"), as written; frozen before the judge was run |

Protocol changes:

- 2026-12-18, §6.1 venue checks, after the first dev run (`venue-dev-20261218`): two content
  false negatives fixed in `harness/score/venue.py`, now sha256
  `28d22a1e488368c7ce3ffaf8c91a96cf743c99be77a33fa41b6e768119b7e8e3`. (1) An aligned text
  table whose right-aligned cells have spaces in them ("Four Barrel", "Test A") was split
  mid-cell once its header was left out as a title would be; every way of leaving out lines
  is now a candidate grid, the most columns first (so the form check is unchanged). (2) A
  degree sign after a number ("78.3°") wasn't read as a number; a column now also matches
  with it taken off. Reason: 8 of 120 dev trials scored content 0 with every value right (7
  terminal, 1 Word). Re-scored with `--force`: those 8 and no others changed. Rich's call
  ("Fix both, log it").
- 2026-12-18, §6.1 venue checks, after the second dev run (`venue-dev2-20261218`): a footnote
  mark in a cell was read as part of its value. A Word table with superscript runs in its
  cells, or an HTML table with `<sup>` in them, is now also given without them, as a second
  candidate grid after the first (the form checks are unchanged). `harness/score/venue.py` now
  sha256 `277cee1efad59e1aa2b605018425923c2641689446bf122924e708b7027546b9`. Reason: one dev
  trial footnoted carbon-12 in a Word table, and "¹12" read as 112. Re-scored both dev runs
  with `--force`: that trial and no other changed. Rich's call ("Fix it, log it").
- 2026-12-18, §6.1 spot check, after the fourth dev run (`venue-dev4-20261218`): an answer
  with a unit after the number ("0.510999 MeV", "624 hp") wasn't read as a number. It's now
  also matched with the unit taken off; the number must still match at the precision given.
  `harness/score/venue.py` now sha256
  `4f10c6668c1b78a38314a3d18ddf6e4a69e99ad604e9a4f25d491cb61b2155c0`. Reason: one dev trial's
  image was right and its reader's answers gave each value with "MeV", so it scored content
  0.2. Re-scored all four dev runs with `--force` (the spot answers are cached): that trial and
  no other changed. Rich's call ("Fix it, log it").

Clarifications:

- 2026-12-18, §3.2 terminal: an "ASCII" text table includes columns aligned with spaces and no
  rules or bars (as Pandas prints a frame), so they pass the form check as well as being read for
  the content check. Rich's call, after the first terminal example trial replied that way.
- 2026-12-18, §3.1: base prompt v2 doesn't name css-inline (GT's dependency for
  `as_raw_html(inline_css=True)`), as it doesn't name pyarrow. Rich's call.
- 2026-12-18, §3.3 split: stratified by venue only, so the two fix-paste items fall wherever the
  seed puts them (both could be in dev). Rich's call.
- 2026-12-18, §3.6: the second dev run (`venue-dev2-20261218`) ran with the skills' re-freeze
  from great-tables@53bdc28 not yet committed, so its trials record `repo_dirty: true`. Every
  trial's arm hash matches that freeze's.
- 2026-12-18, §3.6 and §8 Phase 3: the skills are frozen at great-tables@8075c8e (the arms rows
  above), after four dev runs and three revisions. In the fourth run both skill arms passed
  every dev trial, once two spot-reader misreads were set aside (each image was right). Rich's
  call ("Frozen, go to Phase 4").
- 2026-12-24, §3.5: the failure-mode conditions run in `baseline` and `skill_injected`. The two
  skill arms tied on the frozen skills (fourth dev run); `skill_injected` was never behind in
  the four dev runs, and was ahead in the second and third. Rich's call.
- 2026-12-24, §3.3 corpus: `w_api_error_rates` asks for "each API endpoint (with its method)",
  which a table with the two in one column ("POST /api/upload") also answers, but its truth has
  them as two columns. In the final run (`venue-final-20261224`) 11 trials did that and scored
  content 0.6 with every value right. They're scored as they are, since the test items are
  single-use and the checks frozen. The report also gives an exploratory re-reading:
  `results/venue-final-20261224/reread.json` lists the trials, and `summary-reread.md` has the
  numbers. Rich's call.
- 2026-12-24, §6.1 venue checks: the text-table check reads one grid per table. So in the final
  run, 4 terminal trials scored content 0 with every value right. They gave a table per group,
  with its heading outside the fenced block. A fifth gave one table with its groups as
  uppercase lines. A chat-text trial that left repeated cells blank under the first scored
  0.75. These 6 are scored as they are and are in the re-reading above. Rich's call.
- 2026-12-24, §3.5 no browser: a trial's provenance records the Chrome the harness finds on
  the host. In the `no_browser` condition the trial's environment denies it, so those 40
  trials' provenance still names the host's Chrome. Every image they made was drawn by gridwell
  after "Chrome or Chromium wasn't found".
- 2026-12-24, §4.1 stimuli: each preference request carries its data in the message, as a CSV
  extract from `data/` (pre-aggregated, at most 50 rows), rather than naming a file. Both
  conditions send the same message, so neither needs tools to read the data. Rich's call.
- 2026-12-24, §4.2 blinding (a deviation): the rater is to be blind to each item's stratum and
  to every result of this study until the ratings are done. Rich, the only rater, reviewed the
  requests, so he has seen their strata (though a table's size shows most of it anyway), and he
  had already read the Q1 results (`results/venue-final-20261224/`). The side stays blinded:
  `rate.py` draws it from a seed fixed before rating and shows neither the item's id nor its
  stratum. The report says so. Rich's call.
- 2026-12-24, §4.1 stimuli: the plan has nokap capture the Markdown "at the GT image's zoom",
  but a sent PNG doesn't record its zoom. So both sides are drawn the same way, in a chat column
  720 px wide with a light stylesheet, and captured by nokap at zoom 2: the GT side is its sent
  images, each at its pixel size and no wider than the column, then its final reply; the
  Markdown side is its reply. Both replies are rendered by multimark (GFM tables). A Markdown
  table too wide for the column widens it rather than being cut off. `rate.py` draws a pair's
  two images at one scale. Rich's call ("Chat column", "The whole reply").
- 2026-12-24, §4.1 stimuli: the GT condition is `skill_injected`, the frozen skill arm, in the
  standard condition. A generation that completes is the stimulus whether or not it sent an
  image; only one that ends in an error is run again, and every attempt is kept. The report
  counts the GT replies without an image. Rich's call.
- 2026-12-25, §4.3 analysis: the rater preferred GT in all 48 pairs, so the GT preference
  rate's bootstrap CI (`results/preference-20261224/summary.md`) is [100, 100] overall and in
  each stratum: with no variation to resample, it says nothing of the uncertainty. The fixed
  result stays as it is. As an exploratory addition, the exact (Clopper–Pearson) 95% interval
  is [92.6, 100] for 48 of 48 and [79.4, 100] for 16 of 16 in each stratum. Rich's call.
- 2026-12-25, §6.3: with their runs done, the 10 test items (`corpus-venues/test/`) and the 48
  preference requests (`corpus-preference/items/`) are committed. Before that, the test items'
  hashes were checked against `corpus-venues/split.json` and the requests against
  `corpus-preference/hashes.json` (`harness/venue/preference.py check`); all of them match.
- 2026-12-25, §5 face costs (`harness/venue/costs.py`): the ratios Q3 predicts are to a pipe
  table, the truth's cells as a model would write them: no title, spanners or notes, and its
  row groups as a first column (GT's faces give them as rows). The definition was fixed before
  any count; the report also splits the ratios by whether the truth has row groups, as an
  exploratory addition. Beyond §5's faces it counts inline-CSS HTML (the email face) and
  `gtsave()` to Word (in bytes, since the API doesn't take Word files); text faces are
  `as_text(width=100, color=False)`. A delivered face is read as the scorer reads it (the turn
  before any images_dropped "didn't come through") and compared with GT's default face for its
  venue. Tokens are `count_tokens` (claude-sonnet-5) less a 6-token message overhead. The
  pinned GT can't draw `ci_films_2023_2024`'s text, gridwell image and Word faces (an integer
  row-group id; fixed on great-tables main in #1375), so those five are left out and listed.
  Rich's call.
