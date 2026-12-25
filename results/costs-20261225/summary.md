# Face costs (costs-20261225)

Claude tokens from Anthropic's `count_tokens` (claude-sonnet-5), less the 6-token message overhead; images counted on the PNGs as sent. Render times are the median of 5 warm runs, in the venue env (great-tables 1.3.1.dev310+g4836491d4, gridwell 0.1.0, nokap 0.3.0; Google Chrome for Testing 156.0.8078.80). Medians over the 30 venue truths, with the range in parentheses.

## Q3's predictions

| Face | Ratio to | Predicted | Median (range) | Items in the range |
|---|---|---|---|---|
| markdown | pipe | 1.2–1.6× | 1.10× (0.85–1.33) | 4 of 30 |
| text_box | pipe | 1.3–2.1× | 1.45× (1.01–2.23) | 21 of 29 |
| image_browser_z1 | markdown | about 1× | 0.77× (0.51–1.04) | – |
| image_gridwell_z1 | markdown | about 1× | 0.76× (0.51–1.06) | – |

The pipe table is the truth's cells as a model would write them, without GT's parts: no title, spanners or notes, and the row groups as a first column (GT's faces give them as rows).

Exploratory: the same ratios to the pipe table, by whether the truth has row groups.

| Face | With row groups | Items in the range | Without | Items in the range |
|---|---|---|---|---|
| markdown | 0.99× (0.85–1.27) | 1 of 8 | 1.12× (1.02–1.33) | 3 of 22 |
| text_box | 1.24× (1.01–2.23) | 2 of 7 | 1.45× (1.24–1.85) | 19 of 22 |

## Each truth as every face

| Face | Tokens | Ratio to the pipe table | Bytes | Render time (ms) |
|---|---|---|---|---|
| pipe | 238 | 1.00× (1.00–1.00) | 360 | – |
| markdown | 254 | 1.10× (0.85–1.33) | 527 | 2.0 |
| text_box | 332 | 1.45× (1.01–2.23) | 1,118 | 1.9 |
| text_ascii | 285 | 1.26× (0.92–1.83) | 676 | 1.8 |
| html_full | 11,445 | 49.68× (11.64–104.48) | 24,636 | 2.5 |
| html_lean | 2,876 | 14.09× (5.54–24.60) | 5,950 | 2.5 |
| html_inline | 8,973 | 40.68× (23.97–60.79) | 20,184 | 2.7 |
| image_browser_z1 | 170 | 0.85× (0.55–1.25) | 25,773 | 322.6 |
| image_browser_z2 | 644 | 3.05× (1.46–4.87) | 65,807 | 337.6 |
| image_gridwell_z1 | 167 | 0.85× (0.55–1.38) | 18,351 | 5.7 |
| image_gridwell_z2 | 611 | 2.99× (1.38–5.13) | 40,110 | 8.7 |
| word | – | – | 2,466 | 2.5 |

Word files have no token count; the HTML faces are `as_raw_html()` with GT's full stylesheet, the lean one, and inline CSS (the email face).

The pinned GT couldn't draw these faces, so they're left out of the medians above:

- ci_films_2023_2024: text_box (ValueError: JSON parse error: invalid type: integer `2023`, expected a string at line 1 column 1669)
- ci_films_2023_2024: text_ascii (ValueError: JSON parse error: invalid type: integer `2023`, expected a string at line 1 column 1669)
- ci_films_2023_2024: image_gridwell_z1 (ValueError: JSON parse error: invalid type: integer `2023`, expected a string at line 118 column 24)
- ci_films_2023_2024: image_gridwell_z2 (ValueError: JSON parse error: invalid type: integer `2023`, expected a string at line 118 column 24)
- ci_films_2023_2024: word (ValueError: JSON parse error: invalid type: integer `2023`, expected a string at line 118 column 24)

## Delivered faces (final venue run)

Per trial, the tokens of what the person got (bytes for Word), and in parentheses its ratio to the truth's face for that venue: GT's default, `as_text()`, `as_markdown()`, `as_image()` at zoom 2 (from the browser, or from gridwell with no browser), inline-CSS HTML and `gtsave()` to Word. Medians over the trials that delivered that part; summary.json has the ranges and counts. As the scorer reads a trial, the reply and images are those of the last turn before any images_dropped "didn't come through", and the files are as the trial left them.

| Condition | Arm | Terminal | Text chat | Chat image | Chat image reply | Email | Word (bytes) |
|---|---|---|---|---|---|---|---|
| standard | baseline | 558 (0.76×) | 520 (1.47×) | 502 (1.59×) | 174 (1.47×) | 11,204 (1.55×) | 2,438 (0.99×) |
| standard | skill_injected | 768 (1.16×) | 476 (1.38×) | 530 (1.34×) | 198 (1.66×) | 9,964 (1.31×) | 2,440 (1.00×) |
| standard | skills_loaded | 526 (0.75×) | 420 (1.18×) | 530 (1.53×) | 153 (1.20×) | 8,515 (1.12×) | 2,435 (0.99×) |
| dark_host | baseline | 516 (0.71×) | 450 (1.25×) | 442 (1.41×) | 184 (1.52×) | 10,470 (1.41×) | 2,496 (1.00×) |
| dark_host | skill_injected | 838 (1.22×) | 492 (1.39×) | 596 (1.71×) | 172 (1.48×) | 10,200 (1.34×) | 2,439 (1.00×) |
| images_dropped | baseline | 556 (0.79×) | 392 (1.17×) | 606 (1.74×) | 226 (1.89×) | 11,308 (1.52×) | 2,439 (1.00×) |
| images_dropped | skill_injected | 858 (1.21×) | 458 (1.31×) | 532 (1.52×) | 115 (0.94×) | 9,971 (1.31×) | 2,438 (1.00×) |
| no_browser | baseline | 564 (0.85×) | 438 (1.18×) | 530 (1.56×) | 204 (1.67×) | 11,330 (1.53×) | 2,438 (0.99×) |
| no_browser | skill_injected | 837 (1.18×) | 466 (1.38×) | 534 (1.56×) | 189 (1.63×) | 8,520 (1.17×) | 2,456 (1.00×) |
| no_gridwell | baseline | 540 (0.78×) | 470 (1.35×) | 493 (1.49×) | 196 (1.59×) | 11,470 (1.54×) | 2,514 (1.02×) |
| no_gridwell | skill_injected | 732 (1.07×) | 496 (1.50×) | 740 (1.77×) | 175 (1.51×) | 10,152 (1.33×) | 1,968 (0.80×) |

## Preference stimuli

Tokens per item: the GT side's images and reply, and the Markdown side's reply.

| Items | n | GT images | GT reply | GT total | Markdown | GT total / Markdown | GT images / Markdown |
|---|---|---|---|---|---|---|---|
| all | 48 | 2,027 | 112 | 2,118 | 662 | 3.18× (1.08–10.23) | 3.00× (1.06–9.88) |
| small | 16 | 538 | 78 | 627 | 176 | 2.89× (1.34–5.02) | 2.48× (1.12–4.33) |
| medium | 16 | 2,257 | 168 | 2,406 | 662 | 4.04× (1.48–10.23) | 3.71× (1.25–9.88) |
| large | 16 | 3,444 | 124 | 3,650 | 1,316 | 3.04× (1.08–5.81) | 2.91× (1.06–5.76) |

## Trials

As chatlas recorded them: medians per trial (input is uncached input; cache reads apart), and the total cost. The preference rows are the stimuli only.

| Trials | n | API calls | Input | Cache reads | Output | Cost |
|---|---|---|---|---|---|---|
| venue/dark_host/baseline | 20 | 7 | 4,848 | 32,436 | 1,580 | $0.78 |
| venue/dark_host/skill_injected | 20 | 5 | 6,772 | 56,084 | 1,744 | $0.92 |
| venue/images_dropped/baseline | 20 | 8 | 4,575 | 37,312 | 1,352 | $0.60 |
| venue/images_dropped/skill_injected | 20 | 5 | 3,014 | 46,558 | 1,442 | $0.63 |
| venue/no_browser/baseline | 20 | 6 | 3,992 | 28,332 | 1,142 | $0.54 |
| venue/no_browser/skill_injected | 20 | 5 | 3,506 | 46,257 | 1,314 | $0.61 |
| venue/no_gridwell/baseline | 20 | 8 | 4,069 | 33,826 | 1,210 | $0.78 |
| venue/no_gridwell/skill_injected | 20 | 7 | 6,525 | 71,402 | 1,518 | $1.28 |
| venue/standard/baseline | 50 | 8 | 4,002 | 34,586 | 1,236 | $1.45 |
| venue/standard/skill_injected | 50 | 5 | 2,832 | 46,144 | 1,078 | $1.38 |
| venue/standard/skills_loaded | 50 | 5 | 5,946 | 28,238 | 1,052 | $1.45 |
| preference/gt | 48 | 5 | 10,665 | 56,970 | 1,604 | $3.13 |
| preference/markdown | 48 | 1 | 366 | 0 | 678 | $0.45 |

## Problems

None.
