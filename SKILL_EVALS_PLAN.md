# Great Tables skill + evals: revival plan

> Status: draft v0.1, 2026-10-30. Owner: Rich Iannone.
> Home: `rich-iannone/gt-and-llms` (this repo). The skill itself is proposed to live in
> `posit-dev/great-tables` (see D1).

## 1. Goal

Ship a **Great Tables skill** (written by Rich with model assistance, decided 2026-11-30) and a
**reproducible eval** showing whether it
helps a capable model, Sonnet 5, build tables that do what the prompt asked. The eval
runs agent code through **mcp-console** (a hard requirement from its author), drives the
model with **chatlas** + the Anthropic API, and renders tables with **nokap** (the engine
behind `GT.gtsave()`).

The main question is **intent fulfillment**: does the table answer the prompt, with the
right rows, columns, computed values, structure and formatting, and does it read well?
Matching one particular house style is not the target.

## 2. What we have (inventory)

| Source | What's there | Keep | Change or drop |
|---|---|---|---|
| `HrudithL/gt-skill` | 24 prompts (easy/medium/hard) over 10 datasets; ground-truth `.py` + `.png` per prompt with metadata (`LABEL_SYNONYMS`, `REQUIRED_INSTRUCTIONS`, `CANONICAL_MEASURES`, `SEMANTIC_TYPES`); 4 skill variants (prose/scripts/house/creator); a no-skill baseline; a vision judge with 1/3/5 anchors; a convergence report; contact sheets; per-call cost capture; one skill per run | Prompts, data-prep logic in the ground truths, metadata ideas, the baseline-as-control idea, the judge design (separate model, batched call, N/A when it doesn't apply), convergence, contact sheets, cost tracking | **Engine:** Claude Agent SDK becomes chatlas + mcp-console. **Sidecar:** the `.pth` monkeypatch of `nokap._api` becomes a supported nokap API. **Scoring:** the 6.3k-line regex/AST comparator scores house-style conformance (`#08306B` header band, stub tint, stripe colour, hero-not-bold, `force_sign`), and the winning skill teaches exactly those rules, so the reported +72 lift is partly circular. Replace it with intent checks against the GT object (§6). **Writer model:** Haiku 4.5 becomes Sonnet 5. **Datasets:** airquality and islands (3 + 1 prompts) are deprecated in GT and need replacing. **Ground truths** target GT 0.22.0; GT is now 1.1.0 (the pinned GT has `summary_rows`/`grand_summary_rows`, but their `columns=` raises NotImplementedError). **Data:** the 8 datasets gt-skill's truths use are byte-identical between GT 0.22.0 and the pinned GT |
| `rich-iannone/gt-and-llms` (Nov 2025) | 3 "spec-style" prompts (api_latency, tech_salaries, github_repos) + 6 CSVs; an Inspect + chatlas eval of with vs without `llms.txt`; the blog-style write-ups; Inspect `.eval` logs | The spec-style prompts (a useful counterpoint to gt-skill's vague "intent-style" prompts), the docs-in-context arm idea, the write-ups as narrative material | Move the Inspect harness into `archive/2025-llms-txt/`. Its scorer ("code runs") is too weak. |
| `great-tables@feat-claude-skill` | `SKILLS/SKILL.md`: 74 lines on philosophy and principles, written by Rich | The seed for the `rich` skill | Revise for GT 1.1 (§7), with model assistance since 2026-11-30. Move to its final home (D1). |
| `rich-iannone/skillbuilder` | Skill-eval toolkit: multi-baseline, Bradley-Terry leaderboard, `claude_api` backend | Ideas: the "agent-written skill" baseline, pairwise ranking | Not a dependency for now (D6) |

## 3. Decisions (all confirmed by Rich, 2026-11-05)

| # | Decision | Recommendation | Why |
|---|---|---|---|
| D1 | Where the skill lives | `great-tables/skills/great-tables/` (like `nokap/skills/`), versioned with the API; gt-and-llms evaluates a pinned commit | The skill has to track API changes; evals reference a SHA |
| D2 | How the skill reaches the model (chatlas has no skill loader) | Put the `SKILL.md` body in the system prompt inside a `<skill>` block. Put `references/` on a path the agent can read through Console. The base prompt is the same in every arm. | Measures the skill's content. Whether the skill *triggers* is a separate, later eval. |
| D3 | Agent sees its own render | On by default; run an ablation with it off | That's how people use Claude Code. It's also where layout and wrapping problems get fixed. |
| D4 | Inspect | Drop it. Use a thin harness: JSONL results + Console recordings. | mcp-console already provides sandboxing, the session and the transcript. Inspect would add a second sandbox and tool model on top. |
| D5 | Judge model | Opus 5 (`claude-opus-5`). Never the writer model. | Separation, plus strong vision |
| D6 | skillbuilder | Don't depend on it now. Maybe port the harness in as a backend later. | Keeps this project unblocked |
| D7 | Comparison arms | Baseline (no skill), `llms.txt` in context, Rich's skill, Hrudith's `prose` skill (ported, unchanged) | Shows the lift and gives a fair comparison with the earlier work |

## 4. Integrity protocol (non-negotiable)

1. **Skill authorship is recorded, and skills never see the test split.** Until 2026-11-30
   this read "skills are written without model assistance"; Rich then chose to write the
   `rich` skill with model assistance (as `drafted` already was), so the report describes both
   as model-assisted. Skill text may draw on design principles, the GT docs, other skills and
   dev-split evidence, never on `corpus/test/`. Each skill version is frozen as a git SHA plus
   a sha256 of the skill tree, and every trial records both. `PROVENANCE.md` logs who wrote
   what, and when.
2. **Prompts, assertions and ground truths are human-authored or human-reviewed.** Harness
   code can be model-assisted.
3. **Dev/test split.** About 2/3 of prompts are *dev*: we can look at them while revising the
   skill. About 1/3 are *test*: hidden until the final run. gt-skill's "earn each rule from a
   failure" loop overfits unless the evaluation set is held out.
4. **Freeze the judge rubric and the human-calibration sample** before the main run.
5. **Pin everything:** model IDs, GT version, Console version (recordings capture it), nokap
   version, Chrome version.

## 5. Harness architecture

```
corpus item ──► trial(arm, prompt, repeat)
                 │
                 ├─ fresh workspace dir: data/<csv>, (skill refs if arm has a skill)
                 ├─ fresh mcp-console server (one per trial = one isolated session)
                 │     config: sandbox.profile=workspace (writes only to the trial dir),
                 │             network restricted (nokap's CDP runs over pipes, §5.2),
                 │             python: <uv-locked agent env>, r.resolution=disabled (Phase 0)
                 ├─ chatlas ChatAnthropic(model="claude-sonnet-5", system_prompt=base+arm)
                 │     await mcp_console.chatlas.register(chat, transport_kwargs={cwd, env})
                 │     (register() preserves image results; chatlas.tool() would turn them into placeholders)
                 │     turn and tool-call budget; capture tokens + cost from chatlas
                 └─ deliverable: workspace/table.py that builds `gt_tbl` and calls gt_tbl.gtsave("table.png")
                 
post-trial (outside the agent session):
  re-run table.py in a clean Console session ──► GT object (pickled/introspected),
  as_raw_html(), table.png via nokap ──► scoring (§6) ──► results.jsonl
  copy the Console recording (journal, transcript.md, session QMDs) into the trial dir
```

### 5.1 Layout (this repo)

```
gt-and-llms/
  SKILL_EVALS_PLAN.md
  pyproject.toml            # uv; chatlas, mcp-console[chatlas], great-tables, nokap, polars, pandas
  console/config.yaml       # the Console sandbox + package profile used for every trial
  arms/                     # base_prompt.md, arm definitions (which skill SHA, llms.txt snapshot)
  corpus/{dev,test}/<id>/   # prompt.json, truth.py, intent.py (assertions), notes.md
  data/                     # CSVs (gt datasets + gt-and-llms CSVs)
  harness/                  # run.py (CLI), trial.py, console.py, render.py, score/, judge.py, report.py
  runs/                     # gitignored raw trial dirs
  results/                  # committed, versioned snapshots (results.jsonl + summary)
  report/                   # Quarto write-up (tables built with GT)
  archive/2025-llms-txt/    # the old Inspect work
```

### 5.2 Rendering inside the sandbox (main technical risk)

> **Resolved in Phase 0 (2026-10-30), option 1.** `chrome-headless-shell --single-process` plus
> `sandbox.network.allow_local_binding: true` renders inside Console's sandbox. Full Chrome
> aborts in LaunchServices registration, and multi-process headless-shell is denied
> `mach-register`. Details are in `spikes/phase0/FINDINGS.md`.
>
> **Updated 2026-11-16.** nokap 0.2.0 talks to Chrome over
> `--remote-debugging-pipe` by default on macOS/Linux, so `allow_local_binding` is gone from
> `console/config.yaml`. `harness/prepare.py` and one Sonnet 5 trial
> (`runs/20261116-pin-bump`) pass without it. The original analysis follows.

gt-skill found that headless Chrome can't start under the macOS Claude Code Seatbelt
profile. Console also uses Seatbelt on macOS, so assume the same problem until a spike
proves otherwise. Options, in order of preference:

1. **Chrome for Testing `chrome-headless-shell`** launched by nokap inside the sandbox. It
   touches fewer mach and GPU services than full Chrome. A spike will show whether it
   starts under Console's profile.
2. **A supported nokap "attach" mode.** For example, `nokap.connect(ws_url)` or a
   `NOKAP_CDP_URL` env var: the harness launches Chrome on the host, and `gtsave()` attaches
   over loopback CDP. Needs `sandbox.network.allow_local_binding: true` in Console config.
   This replaces gt-skill's `.pth` monkeypatch with a real API.
3. **Fallback:** the agent writes the HTML (`gt_tbl.write_raw_html()`), and the harness
   renders it on the host between turns. This is worse for the visual feedback in D3.

**Getting the image back to the model:** Console only captures pyplot figures (plus R plots).
Short term: put a `show_png(path)` helper in the base prompt, the same in every arm, that
draws the PNG with `plt.imshow` so Console returns it. Ask the mcp-console author whether
Python rich display (`IPython.display.Image` / `image/png` MIME) could be captured; that
would make the helper unnecessary.

### 5.3 nokap work items (Rich maintains it)

Revised after Phase 0. The attach API (option 2) is no longer needed.

- Detect or install `chrome-headless-shell` (for example, `nokap install-chrome`); prefer it when present
- A supported way to add Chrome args without code changes (for example, `NOKAP_CHROME_ARGS`),
  or automatic `--single-process` when a sandbox is detected. This replaces the spike's
  `sitecustomize.py` shim.
- ~~Optional: CDP over `--remote-debugging-pipe`, which drops the loopback port and the
  `allow_local_binding` requirement~~ Done on nokap `main` (#2), and the default on POSIX
- Fix: `Chrome.__del__` raises `AttributeError` when `__init__` fails before `_process` is set
- `nokap doctor` reports sandbox-related launch failures clearly (SIGABRT from LaunchServices,
  `bootstrap_check_in ... Permission denied`)
- Then: `gtsave()` passes through unchanged. Check that the GT test suite still passes.

## 6. Scoring: intent first

| Layer | What | How |
|---|---|---|
| L0 Mechanics | `table.py` runs; yields a `GT`; renders to PNG | Re-execution in a clean session |
| L1 Intent assertions (deterministic) | Per-prompt checks written by a human: required columns present, row filter/count, sort order, grouping by X, spanner over {a, b}, stub = X, title present, currency/percent/sep formatting on named columns, conditional highlight on rows meeting a condition, `sub_missing` applied when NAs exist | `corpus/<id>/intent.py` checks the **GT object** (`_boxhead`, `_stub`, `_spanners`, `_styles`, `_formats`) and the rendered cell text, not regex over the source. A shared assertion library keeps each prompt to about 5–15 lines. |
| L2 Data correctness | Displayed values match the ground-truth computation | Compare the GT's underlying frame to `truth.py`'s frame: tolerant numeric match, label synonyms, order-insensitive unless the prompt asks for an order |
| L3 Judge: absolute | Intent fulfillment + readability (1/3/5 anchors): answers the question; labels name the right concepts; sensible hierarchy; appropriate precision; fits the viewport | Opus 5 reads the **prompt + candidate PNG** (+ a data schema summary). It does **not** see the ground-truth PNG as a target, so it can't reward copying one author's style. |
| L3' Judge: pairwise | Skill arm vs baseline (and vs prose) for the same prompt and repeat | Blind A/B, both orders, ties allowed. Gives win rate and Bradley-Terry scores. |
| Process | Turns, cells run, Python errors, **GT API errors** (AttributeError/TypeError on GT calls, a direct measure of what the skill fixes), tokens, cost, wall-clock | Parsed from the Console journal + chatlas |
| Convergence | Agreement across repeats on structure (stub, groups, spanners, formats, visible columns) | Simplified port of gt-skill's convergence fields, read from the GT object |

**Judge calibration:** before the main run, Rich rates a stratified sample of about 50
tables, blind to arm. Report judge vs human agreement (Spearman for absolute scores,
agreement rate for pairwise). If agreement is weak, revise the rubric and recalibrate,
then freeze it.

**Headline metrics:** L1 pass rate, L2 correctness, L3' win rate vs baseline, and GT API
error rate. Each is reported per arm with bootstrap CIs over prompts, on the **test**
split, alongside cost per trial.

## 7. Corpus refresh

- Port gt-skill's 24 prompts. Replace the 4 airquality/islands prompts with prompts on
  current datasets (illness, reactions, photolysis, nuclides, peeps, sza, exibble).
- Add gt-and-llms's 3 spec-style prompts, and add more of that style so both styles are
  represented (tag: `style: intent | spec`).
- Add prompts that exercise features newer than gt-skill: nanoplots, `fmt_icon`/`fmt_image`,
  summary rows, units notation, `cols_merge*`, and locale formatting.
- Regenerate every `truth.py` on GT 1.1.0. These are reference implementations for L2 data
  checks, not style targets.
- Target about 36 prompts, roughly 24 dev / 12 test, stratified by difficulty and style.

## 8. Phases

| Phase | Work | Exit criterion |
|---|---|---|
| **0. Spikes** ✅ 2026-10-30 | (a) chatlas + `mcp_console.chatlas.register` + Sonnet 5: one trial end to end, image returned to the model; (b) nokap/Chrome under the Console sandbox on macOS (§5.2 options 1→2); (c) measure the cost and latency of one trial | A table rendered from inside Console and seen by the model; a cost-per-trial estimate. **Met:** $0.015–0.14 and 10–63s per trial; see `spikes/phase0/FINDINGS.md` |
| **1. nokap** ✅ 2026-11-16 | Attach API and/or headless-shell support; release | `gtsave()` works inside the Console sandbox. **Status 2026-11-05:** `feat-sandboxed-chrome` is merged to nokap `main` (adds `install-chrome`, `NOKAP_CHROME_ARGS`, an automatic `--single-process` retry, and the `__del__` fix). Not yet on PyPI, which is still at 0.1.0. **2026-11-16:** pipe transport merged (#2) and is the default on POSIX; released as nokap 0.2.0 on PyPI (tag at 0273091), which the agent env now pins. **Met.** |
| **2. Repo reset** | Archive the 2025 work; uv project; Console config; skeleton harness | `harness/run.py --arm baseline --prompt <id>` produces a trial dir. **Met 2026-11-05:** `runs/phase2-check-deny/baseline/api_latency/r1` (3 tool calls, 1 image, 11s, $0.022). The agent's only tool is Console's `send`. The sandbox denies reads of the repo (corpus, arms, runs, `.env`, `.git`), its sibling projects, `~/py_projects` and `~/.claude`, and `harness/prepare.py` checks this on every setup. The agent env pins GT `main` 9516ea8 and nokap 0.2.0 from PyPI (Q4; bumped 2026-11-16 from 024ca9d and nokap `main` c74bd46, together with mcp-console 0.0.6 → 0.0.7, whose `send()` now returns a `ConsoleResult`); Chrome for Testing 156.0.8078.80 is installed into `.browsers/` by `harness/prepare.py`. |
| **3. Corpus** | Port, replace and add prompts; `truth.py` on GT 1.1; human-written `intent.py`; dev/test split | All truths render; all assertions pass on their own truth. **Status 2026-11-05:** 36 items (12 easy / 12 medium / 12 hard; 10 spec, 26 intent), and all 36 truths render. 20 are gt-skill ports in `corpus/unsplit/` (prompts verbatim). The 3 gt-and-llms spec prompts have model-drafted truths, reviewed by Rich. 13 model-drafted items (2 airquality/islands replacements, 4 more intent items, 7 spec items on newer features) have prompts and truths reviewed by Rich. The L1 library (`harness/score/intent.py`, 47 tests) reads every truth correctly. No `intent.py` yet (Rich writes these). `harness/split.py --seed N` makes the split: 24 dev / 12 test in a dry run. Possible GT gaps found: `fmt_chem` leaves `O(^1D)` literal; locale `de` puts € before the amount. **2026-11-16:** `intent.py` drafted for all 36 items, model-drafted at Rich's request and reviewed by him the same day (§4.2); all 36 pass on their truths (`check_corpus.py`). The gt-skill items keep Hrudith's `REQUIRED_INSTRUCTIONS` (row counts, grouping, sort within groups) and add little, since L2 checks their data; the spec items have one check per bullet. To keep the checks from being stricter than the prompts, they accept other readings (a flag as SVG or emoji, a normal range in one column or two), and `values_match` now compares text with sub- and superscripts as plain digits (`fold`). Bare tables of the truths' data fail every spec item's formatting and styling checks; all 8 `api_latency` trials so far pass 7/7 once the highlight needn't cover the stub cell. **Split 2026-11-16** with seed 23 (Rich's choice): 24 dev / 12 test, stratified by difficulty and style; `corpus/split.json` records the seed and each item's file hashes. **Met.** |
| **4. Scoring** | L0–L2, process metrics, convergence; judge rubric; calibration sample | Judge vs human agreement meets the bar; rubric frozen. **Status 2026-11-05:** L0–L2, structure and process metrics are built (`harness/score_trials.py`, `harness/summarize.py`). Each `table.py` is re-run in a fresh, model-free Console session under the trial sandbox. L2 matches each of the truth's visible columns to a candidate column by values (an `intent.py` can narrow this with `DATA_COLUMNS`). GT API errors are counted from the trial's Console recordings. Checked end to end on 3 baseline trials of `api_latency` (`runs/phase4-check`). The judge's rubric is drafted (`judge/`) and awaits Rich's review. **2026-11-16:** the judge is built (`harness/judge.py`): Opus 5 via chatlas structured output, absolute grades per trial and pairwise verdicts in both orders; renders taller than one image are sent as parts cut between rows. `summarize.py` reports the mean grade per arm and each comparison's win rate and order consistency, and warns on mixed judge instructions. Calibration tooling is built (`harness/calibrate.py`: a blind sample stratified by arm × difficulty, a rating page and CSV, and Spearman / within-1 / verdict agreement). Checked live on `runs/20261116-pin-bump` (absolute) and a scratch pair (pairwise). With two or more comparisons, `summarize.py` also fits Bradley-Terry to all of them (each arm's probability of beating baseline, bootstrapped over prompts; one virtual tie per compared pair keeps an unbeaten arm finite). Not done: the calibration sample itself, which needs pilot trials across arms and Rich's ratings. **2026-11-30:** calibrated on `runs/pilot-20261116` (seed 1): Rich rated 50 tables (`calibration/pilot`) and 46 prose-vs-baseline pairs (`calibration/pilot-pairs`) with `harness/rate.py`. Renders that fit when shrunk to 70% are now sent to the judge whole, not cut into parts, which it had read as a layout fault; the pilot was re-judged ($12.99; old records in `judge-before-scaling.tar.gz`). Agreement after re-judging: absolute Spearman 0.11 on the mean grade (within 1 point on all 50; answers_prompt untestable, Rich gave every table 5); pairwise 0.46 of the judge's verdicts match Rich's. Rich preferred prose in 41 of 46 pairs and called no ties; the judge's verdicts were 40 prose, 27 baseline, 25 ties. The judge repeats only 73% of its own pairwise verdicts on a re-run. **Decision (Rich):** agreement is weak, but the evals go ahead without revising the rubric. Judge metrics (L3, L3') are reported with this agreement alongside; the gap is systematic (the judge understates the prose skill's advantage relative to Rich). Rich reviewed the `judge/` text unchanged on 2026-11-30; the rubric and instructions are frozen at the hashes in PROVENANCE. Met, with the weak agreement above noted |
| **5. Skill authoring** (Rich, model-assisted since 2026-11-30) | Revise the `feat-claude-skill` SKILL.md for GT 1.1: API-accurate method guidance, common mistakes, references/ | Skill v1 frozen (SHA + hash in PROVENANCE.md). **Tooling 2026-11-16** (no skill text): `harness/freeze_skill.py` copies `skills/great-tables/` from a great-tables commit (not the working tree) into `arms/rich/skill` and records the SHA and tree hash in PROVENANCE.md. `harness/check_skill.py` checks every GT method, `loc`/`style`/`vals` name and call signature a skill uses against the pinned GT; on the prose arm it finds `opt_table_font(size=...)`, which GT doesn't have. `harness/api_errors.py` tallies the GT API errors trials hit, by arm and prompt, for reading dev runs of baseline and prose. `skills/great-tables/` isn't on great-tables `main` yet (only on Hrudith's `gtskill/skill-package-integration` branch), so nothing is frozen. **Drafted arm 2026-11-30**: Rich chose to add a model-drafted skill as its own arm (`drafted`, `arms/drafted/skill/SKILL.md`), an exception to §4.1 recorded in PROVENANCE.md; `rich` stays human-written. It draws only on the existing skills and dev-split evidence (the test split stays held out), and goes to dev trials once Rich has reviewed it. Reviewed and frozen 2026-11-30 (tree sha256 in PROVENANCE.md); dev run in `runs/pilot-20261116` ($9.35): judge 4.78 vs baseline 4.68, pairwise win rate 55% [43%, 68%], GT API error rate 17% vs 15%; the agent opened a reference file in 11 of 48 trials. **Rich's skill, 2026-11-30:** Rich chose to write `rich` with model assistance too, on the great-tables branch `feat/skill`, from his January SKILL.md, table-design principles, the drafted skill and dev evidence. Merged in great-tables #1229 and frozen 2026-12-01 from 86f2521 (tree sha256 in PROVENANCE.md); `check_skill.py`: 0 problems. Dev run (rich + baseline × 24 dev × 2, new pin) in `runs/dev-20261201` ($13.68: trials $5.94, absolute judge $3.70, pairwise $4.04): L1 all-pass 90% vs 81% (+8 [+2, +17]), L2 85% vs 82%, judge 4.75 vs 4.75, pairwise win rate 53% [42%, 64%], GT API error rate 10% vs 12%, $0.073 vs $0.051 per trial. The agent opened `references/api.md` in 15 of 48 trials (6 of them read only `[:3000]` of its 9.8 KB) and `examples.md` in 2. **Revision 2026-12-01:** Rich chose one small revision from that run (great-tables #1233: print `api.md` whole; `rows=` functions return a boolean Series; summary `fmt=` maps a list to a list; `cols_move_to_start` for stub columns; CLDR skeletons for dates), re-frozen from 8ae30f8 (tree sha256 in PROVENANCE.md). Rerun of `rich` only in `runs/dev-20261202`, with baseline's trials copied from `dev-20261201` ($9.19: trials $3.28, absolute judge $1.93, pairwise $3.98): L1 all-pass 94% vs 81% (+12 [+4, +23]), L2 84% vs 82%, judge 4.85 vs 4.75, pairwise win rate 58% [47%, 68%], GT API error rate 8% vs 12% (-4 [-15, +6]), $0.068 vs $0.051 per trial, convergence 76% vs 68%. The agent opened `api.md` in 26 of 48 trials (up from 15), but read it whole in only 16 of those (it read `[:3000]` first in 13). Each of the rules #1233 added was still broken once: `date_style="long"` (exibble_german_locale), `cols_move(after=)` with a stub column (countrypops_g7_flags) and a summary `fmt=` treating its input as a scalar (sp500_quarterly_summaries). **Rich froze 8ae30f8 as the final `rich` skill (2026-12-01)**, rather than revising further on the dev split |
| **6. Pilot** | All arms × dev split × 2 repeats | Numbers look sane; budget for the full run confirmed. **Partial pilot 2026-11-17** (`runs/pilot-20261116`): baseline, llms_txt and prose × 24 dev × 2 repeats; rich waits for the frozen skill. $19.71 for trials (prose $0.29 each, 5× baseline), $5.69 absolute judge, $8.11 pairwise. The prose skill says `gt.gtsave(...)`, against the base prompt's `gt_tbl`, so 27 prose scripts had no `gt_tbl`; the re-run now scores the GT a script saved, with a NoGtTbl warning (Rich's call). The absolute judge is near its ceiling (79% of grades are 5, baseline 4.64), so pairwise carries the judge signal: prose beats baseline 62% [48, 76], llms_txt 44% [35, 54] |
| **7. Iterate** | Rich revises the skill on dev results (model-assisted); re-run dev only | Skill v-final frozen |
| **8. Final run** | All arms × test split × 5 repeats (+ the D3 ablation) | `results/<date>/` committed. **Before it (decided 2026-11-30):** fix the agent's ASCII locale, under which `exec(open("table.py").read())` fails on any non-ASCII character (all 48 dev prose trials, about 15 of baseline's and llms_txt's). Dev runs keep the old environment so their arms stay comparable. **Done 2026-12-14:** `LANG: en_US.UTF-8` under `environment:` in `console/config.yaml`. `PYTHONUTF8` was tried first and has no effect: Console applies `environment:` after Python starts, then sets the locale from it, so `LANG` works and `PYTHONUTF8` doesn't (a prose smoke trial still failed with it). `harness/prepare.py` now checks it ("exec a non-ASCII script"; fails without `LANG`). **Prep for the run (2026-12-14):** ablation arms `baseline_norender` and `rich_norender` (Rich's choice): `arms/base_prompt_norender.md` (no render helper; reviewed by Rich 2026-12-14), and the harness replaces any image in a tool result with a text note and records `images_withheld` (`harness/trial.py`, `tests/test_arms.py`). `llms_txt` re-snapshotted from the 4a08253 deploy. Smoke run `runs/smoke-20261214` (7 arms × test item `constants_planck_units` × 1, before the `LANG` fix): all L0 ok, L1 8/8, L2 1.00, $0.54; only prose hit the encoding error; the norender trials returned no images to withhold. **Run 2026-12-14 (`final-20261214`, Rich approved ~$87):** 7 arms × 12 test prompts × 5 repeats = 420 trials, all L0 ok; absolute judge on all 420; pairwise 60 pairs each for llms_txt/prose/drafted/rich vs baseline, rich vs drafted and rich vs prose. Spend $78.64 (trials $34.83, absolute $15.27, pairwise $28.53). The norender arms withheld an image in 2 of 120 trials. Snapshot in `results/final-20261214/` (`harness/snapshot.py`: results.jsonl, pairwise.jsonl, summary.json/.md, provenance.json) |
| **9. Publish** | Quarto report in `report/`; ship the skill in great-tables; blog post | Report and skill PR live. **Decided 2026-11-30:** the `drafted` skill stays in gt-and-llms as a frozen eval arm (v1 for comparison) and doesn't go into great-tables. The `rich` skill, written in `great-tables/skills/great-tables/` (D1) with model assistance, is the shipping candidate; whether it ships is decided on the test results. **Decided 2026-12-01:** the report (`report/index.qmd`, methods drafted) goes on this repo's GitHub Pages (https://rich-iannone.github.io/gt-and-llms/). **Changed 2026-12-14:** Rich chose to publish the draft now rather than after the final run. Pages is set to deploy from GitHub Actions, so `.github/workflows/publish-report.yml` renders `report/index.qmd` with Quarto 1.9.37 and deploys it on every push to `main` that touches `report/` (no `gh-pages` branch). The repo is public, so `corpus/test/` is readable by anyone and may reach future training data: treat this test split as single-use **2026-12-14:** the report's summary, results and ablation sections are drafted from `final-20261214` (model-drafted, for Rich's review), with a contact sheet of `github_repos` r1 in `report/figures/` (the publish workflow copies it). The draft conclusion supports keeping the skill in great-tables. Left: the Hrudith credit (§10 Q3) |

## 9. Risks

- **Chrome in the sandbox** (§5.2). Phase 0 de-risks it; option 3 always works.
- **Judge bias toward verbose or colourful tables.** The rubric anchors are about intent,
  calibration happens first, and pairwise order is swapped.
- **Cost growth.** Arms × prompts × repeats × (writer + judge). Set the budget after the pilot.
  Use an `--estimate` dry run and a result cache keyed by (arm SHA, prompt hash, model, repeat).
- **mcp-console churn.** It is a development preview. Pin the version and keep the
  integration in `harness/console.py`.
- **Skill format portability.** D2 injects the skill into the system prompt rather than using
  Claude Code's loader. Note this in the report. A later check can run the same skill under
  Claude Code + Console.

## 10. Open questions

1. ~~D1–D7 above.~~ Confirmed 2026-11-05.
2. Should the final run include a second writer model (for example, Haiku 4.5) to show the
   lift on a weaker model? It's cheap to add after the Sonnet 5 run.
3. Is Hrudith involved: as a reviewer of the ported corpus, or credited in the report?
4. Which GT version the eval pins. great-tables `main` is 779 commits past v1.1.0. The
   pandas-int64 nanoplot failure Phase 0 hit (BUGS.md #115 (b)) is already fixed on `main`
   by #1008, so it doesn't need filing. Recommendation: pin the next GT release (or a `main`
   SHA in `agent-env`) so the skill and the eval target the same API. **2026-11-16:** bumped
   to `main` 9516ea8 (1335 commits past v1.1.0, mostly GTI). All 36 truths still pass
   with L2 = 1.00. 16 `truth.png` files came out 2px taller, most likely from the column-label
   padding and footer-order fixes (#1134, #1133), and were regenerated. Re-pin to the latest
   `main` once more before freezing skill v1, so the skill is written against the API it's
   evaluated on. **2026-11-30:** re-pinned to `main` 4a08253 (1.2.1.dev421, 558 commits past
   9516ea8; v1.2.0 was tagged 2026-11-20 at 421 commits behind it). Narwhals is now a GT
   dependency. All 36 truths pass with L2 = 1.00, and every `truth.png` is byte-identical.
   `check_skill.py`: drafted 0 problems, prose the same 1 as before. Of the eval datasets, only
   countrypops differs from the new pin's: GT now keeps Namibia's `country_code_2` `"NA"`
   (210176b), which `data/countrypops.csv` has empty; `data/` is left as is. The November
   pilot (`runs/pilot-20261116`) ran on 9516ea8, so dev runs from here on go in a new run dir
   with baseline re-run alongside. The `llms_txt` snapshot is still from 9516ea8; rebuild it at
   the new pin before the final run. **Done 2026-12-14:** replaced with `llms.txt` as the docs CI deployed it at 4a08253
   (great-tables `gh-pages` f37363fd6; the old snapshot is byte-identical to the 9516ea8 deploy,
   489b1555f). It's 33 KB against 24 KB: great-docs now gives each of its 199 links a one-line
   description.
