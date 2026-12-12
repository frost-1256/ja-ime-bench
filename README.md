# ja-ime-bench

A neutral, deliberately strict benchmark for Japanese IMEs. It covers ordinary
chat, email, schedules, work, technology, news and study text, then adds
numbers, proper nouns, idioms, rare surnames and literary expressions. The
primary 500-item set is intended for finished builds, not for tuning.

The difficulty target is **about 80% strict exact match with Sweet IME +
Sweet-zenz v1.2 (Q8)**. The measured baseline is **81.8% (409/500)**.

## Sets

| File | Items | Purpose |
| --- | ---: | --- |
| `sets/bench500.jsonl` | 500 | Primary benchmark. One reference per item; strict exact match. |
| `sets/standard.jsonl` | 400 | Easier everyday regression set. Allows common alternate orthography. |
| `sets/holdout-2026-12.jsonl` | 84 | Decontaminated post-cutoff holdout (Wikipedia + GitHub). Not calibrated. |

`bench500.jsonl` SHA-256:
`56dba53032e5b7ccc2a9c79bf993fc89d168c2c9142264276c50ce1cb6e90876`

`standard.jsonl` SHA-256:
`8106b3bc5a0a0ede68b1ba661e2e3b55251948c5f3da3f525df5737697cac57e`

Each line is a JSON object:

| Field | Meaning |
| --- | --- |
| `id` | `category-NNN`, unique |
| `category` | Category name |
| `reading` | Hiragana/digit input, including punctuation |
| `expected` | Accepted outputs. `bench500` has exactly one; `standard` may have one alternate spelling |
| `context` | Not used in version 1 |

## Composition of `bench500`

| Category | Items | Content |
| --- | ---: | --- |
| `chat` | 37 | Casual messages, plans, reactions |
| `email` | 36 | Business email, requests, acknowledgements |
| `schedule` | 36 | Dates, times, reservations, travel |
| `life` | 36 | Shopping, food, health, home |
| `work` | 36 | Meetings, reports, proposals |
| `tech` | 36 | Phones, PCs, apps, accounts, networks |
| `news` | 36 | Short expository and news-style sentences |
| `study` | 37 | School, lessons, homework, exams |
| `numbers` | 50 | Dates, counters, money, fractions, special readings |
| `proper` | 50 | Historical figures, companies, stations, landmarks, places |
| `idioms` | 30 | Common four-character idioms and set phrases |
| `names` | 50 | Real but rare surnames with nonstandard readings |
| `classical` | 30 | Literary and editorial expressions |

The eight everyday categories are drawn from `standard.jsonl`. The hard slices
are intentionally over-weighted: numbers and rare names are each 10% of the
set, so a dictionary-only IME will score well below 80%.

## Baseline

Windows release build on a Ryzen 5 5600X, `data/system.dict`, one pass after
loading the model. v1.2 numbers are the median of three runs; the other two are
single reference runs. Timings vary with CPU load; compare medians of repeated
runs.

| Engine | Strict Acc@1 | MinCER | Mean | p95 |
| --- | ---: | ---: | ---: | ---: |
| Dictionary only | 74.4% (372/500) | 3.58% | 0.11 ms | 0.20 ms |
| + zenz v3.1 xsmall | 76.0% (380/500) | 3.43% | 3.78 ms | 6.01 ms |
| + Sweet-zenz v1.2 Q8 | **81.8% (409/500)** | **2.43%** | **18.31 ms** | **28.64 ms** |

The 95% Wilson interval for the v1.2 strict score is 78.2-84.9%. The v1.2 model
file used here is `sweet-v1.2-q8.swz`, SHA-256
`692a25e2e7419ac1e4cd5906ba27a3e925a5db2a2930b8242ed65fe74bd9e80`.
The model is not distributed with this repository.

### Per category (Sweet-zenz v1.2)

| Category | Items | Strict | MinCER | Mean ms | p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| chat | 37 | 32/37 (86.5%) | 1.59% | 15.19 | 31.10 |
| email | 36 | 33/36 (91.7%) | 0.47% | 18.70 | 26.04 |
| schedule | 36 | 36/36 (100.0%) | 0.00% | 17.29 | 23.02 |
| life | 36 | 33/36 (91.7%) | 0.66% | 17.01 | 25.18 |
| work | 36 | 34/36 (94.4%) | 0.44% | 17.72 | 24.82 |
| tech | 36 | 34/36 (94.4%) | 0.38% | 16.73 | 24.82 |
| news | 36 | 35/36 (97.2%) | 0.16% | 18.90 | 25.27 |
| study | 37 | 36/37 (97.3%) | 0.36% | 16.99 | 22.86 |
| numbers | 50 | 15/50 (30.0%) | 8.40% | 22.80 | 42.20 |
| proper | 50 | 43/50 (86.0%) | 1.14% | 19.65 | 28.29 |
| idioms | 30 | 29/30 (96.7%) | 0.83% | 17.16 | 22.46 |
| names | 50 | 26/50 (52.0%) | 8.52% | 19.10 | 33.80 |
| classical | 30 | 23/30 (76.7%) | 4.64% | 18.50 | 33.67 |
| **all** | 500 | **409/500 (81.8%)** | **2.43%** | **18.31** | **28.64** |

## Construction and neutrality

1. Items were written for this repository before conversion results were
   inspected. Categories and counts were fixed first; items were not selected
   by difficulty or by whether a particular engine passes.
2. Readings were generated with fugashi 1.5.2 and unidic-lite 1.0.8, then every
   token was reviewed independently of any IME. Numbers, rare names and
   literary expressions use manually written readings to avoid analyzer errors.
3. Separate probe sets were used to calibrate the mix of everyday, number,
   proper-noun and rare-name items. No item was removed or replaced after the
   final 500-item run.
4. `bench500` is strict: the first candidate must equal the single authored
   reference exactly. Orthographic choices, including kanji numerals in the
   `numbers` category, are part of the target. `standard` is the easier
   companion set and accepts 31 common alternate spellings.
5. The set is frozen. Do not tune dictionaries, weights, prompts or search
   parameters on `bench500`; use `standard`, a separate development corpus, or
   a private split instead.

## Validity and contamination

- **No overlap with existing evaluation data.** All 500 readings, all references,
  and every reference of 12 or more characters were checked against AJIMEE-Bench
  v1/v2. Exact reading overlap, exact reference overlap, and substring overlap
  are all zero. Exact `(reading, reference)` pairs also do not overlap
  `everyday.tsv` or `newwords.tsv`.
- **The exact items postdate the model.** `sweet-v1.2-q8.swz` was created on
  2026-12-09; these items were written on 2026-12-12. The exact sentences cannot
  have been in that model's training data. The training corpus is not available,
  so phrase-level familiarity with common names, idioms or phrasing cannot be
  excluded. That is general language knowledge, not item leakage.
- **No dictionary injection.** The measurements use the normal Mozc/Sudachi
  system dictionary. No benchmark item was added to it, and no user dictionary
  is loaded. The benchmark words are ordinary vocabulary that any Japanese IME
  dictionary contains.
- **The 81.8% is a calibrated regression baseline, not an unbiased held-out
  estimate.** Probe sets showed how each slice behaved; the 500-item mix was
  chosen to land near 80%, readings were corrected after independent review,
  and the 290 everyday items had already been measured in the 400-item standard
  set. One ambiguous sentence was clarified (`東京と新大阪` vs `東京都新大阪`);
  no reference was rewritten to match engine output, and no item was removed
  because v1.2 failed it.
- **The standard set's accepted variants are output-informed.** The 31 alternate
  spellings were added after the first run. They do not change the strict score;
  use strict Acc@1 when comparing across versions.

For an unbiased estimate, freeze a fresh split before running it and do not
adjust composition, readings or references afterward. Treat `bench500` as a
development and regression target, not as evidence of unseen generalization.

## Decontaminated holdout (2026-12)

`sets/holdout-2026-12.jsonl` is a separate 84-item probe built from text
published after the Sweet-zenz v1.2 artifact (created 2026-12-09 00:49):

| Source | Items | Cutoff rule |
| --- | ---: | --- |
| Japanese Wikipedia new pages | 48 | Page created after 2026-12-09T01:00Z |
| Japanese Wikipedia edits | 19 | Diff added after the same cutoff |
| GitHub READMEs | 17 | Repository pushed after the cutoff; MIT, Apache-2.0 or CC license |

The set was frozen before the first Sweet IME + v1.2 run. SHA-256:
`24f3c922be25265c346bcc51b3476fa5632d8bfb561c79071929911180493c31`.

Decontamination checks:

- Exact reading and reference overlap with AJIMEE-Bench v1/v2, `bench500`,
  `standard`, `everyday.tsv` and `newwords.tsv` is zero.
- The largest 8-character n-gram containment against those sets is 0.11.
- Readings were generated with UniDic and cross-checked with Sudachi; items
  with uncertain readings or broken Markdown were dropped, not selected by
  engine output.
- Every item carries its source URL, revision or repository timestamp, and
  license.

Sweet IME results on the frozen set. The engine is `main` at `626ee44` with
the benchmark runner; the dictionary is `data/system.dict`. Accuracy is from
the frozen set; timings are the median of three passes on the same Ryzen 5
5600X.

| Engine | Strict | MinCER | Mean ms | p95 ms |
| --- | ---: | ---: | ---: | ---: |
| Dictionary only | 33/84 (39.3%) | 5.49% | 0.39 | 0.62 |
| + zenz v3.1 xsmall | 46/84 (54.8%) | 3.61% | 14.76 | 37.21 |
| + Sweet-zenz v1.2 Q8 | **68/84 (81.0%)** | **1.69%** | **59.87** | **129.16** |

Per source with Sweet-zenz v1.2:

| Source | Items | Strict | MinCER | Mean ms | p95 ms |
| --- | ---: | ---: | ---: | ---: | ---: |
| Wikipedia new pages | 48 | 41/48 (85.4%) | 1.63% | 66.93 | 181.52 |
| Wikipedia edits | 19 | 13/19 (68.4%) | 2.42% | 66.05 | 129.05 |
| GitHub READMEs | 17 | 14/17 (82.4%) | 1.05% | 32.80 | 60.71 |
| **all** | 84 | **68/84 (81.0%)** | **1.69%** | **59.87** | **129.16** |

The 95% Wilson interval is 71.3-87.9%. The set was committed as `c4edb45`
before the first run and was not changed afterward. v1.2 is about four times
slower than zenz v3.1 xsmall here, but converts far more of these long, rare
sentences correctly. These longer sentences are also slower than `bench500`.

This is a small, encyclopedic/technical probe, not an everyday benchmark. It
supplements `bench500` and is not calibrated to the 80% target. GitHub recency
is weaker than Wikipedia: the repository was pushed after the cutoff, but the
README text itself may be older. Phrase-level familiarity with common facts
cannot be excluded even when the exact sentence is new.

## Metrics

- **Strict Acc@1** - the first candidate equals the authored reference.
- **Accepted Acc@1** - the first candidate equals any reference. For
  `bench500` this is identical to strict.
- **MinCER** - minimum character error rate over the references, using Unicode
  scalar values. Lower is better.
- **Latency** - conversion time per sentence from the IME. Model and dictionary
  load are excluded. Report mean and p95, and compare medians of at least three
  runs.

## Running

Python 3.12 or newer is required. The tools use only the standard library.

Validate the checked-in data:

```sh
python tools/validate.py
```

Run Sweet IME and score accuracy plus speed:

```sh
python tools/run_sweet_ime.py \
  --cli /path/to/sweet-cli \
  --dict /path/to/system.dict \
  --zenz /path/to/sweet-v1.2-q8.swz \
  --set sets/bench500.jsonl
```

Omit `--zenz` to measure the dictionary alone. The runner needs the
`eval-practical` command from Sweet IME PR #346 (or a build containing it). It
sets `SWEET_DUMP`, reads the per-item timings, and prints both the CLI output
and a Markdown table.

To score any other IME, write one prediction per line:

```json
{"id": "chat-005", "output": "めっちゃ美味しかった！", "ms": 12.3}
```

or `id<TAB>output<TAB>ms`, then run:

```sh
python tools/score.py --set sets/bench500.jsonl --predictions predictions.jsonl
```

`--json path.json` writes the full summary as JSON.

## Limitations

- The set is authored, not a random sample of real user input. It cannot cover
  every register, dialect, name, or domain term.
- Version 1 has no left context; each sentence is converted in isolation.
- Only the first candidate is scored. Candidate-list recall is not measured.
- Rare surnames and special number readings are over-weighted on purpose. They
  are practical in news, forms and mail, but they are not everyday frequency.
- Five hundred items give roughly a 3.5-point standard error near 80%; small
  differences between builds need repeated runs.
- Strict exact match penalizes valid alternate orthography. Use
  `standard.jsonl` for the more forgiving view.

## License

`sets/bench500.jsonl` and `sets/standard.jsonl` are released under
[CC0 1.0](https://creativecommons.org/publicdomain/zero/1.0/).

`sets/holdout-2026-12.jsonl` is a mixed-license collection:

- Japanese Wikipedia items are derived from
  [Japanese Wikipedia](https://ja.wikipedia.org/) and are licensed under
  [CC BY-SA 4.0](https://creativecommons.org/licenses/by-sa/4.0/). The
  `source` object records the article title, revision, timestamp and URL.
- GitHub items remain under the license recorded in each `source.license`
  (MIT, Apache-2.0 or CC). The `source` object records the repository URL.

See `LICENSE-DATA` for the summary. The Python tools are released under the
MIT License - see `LICENSE`.
