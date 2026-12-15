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
