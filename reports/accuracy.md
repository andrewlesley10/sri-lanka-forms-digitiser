# Accuracy on synthetic test

2026-12-22 · Tesseract 5.5.6 · 200 forms · 1 worker · flag below 93%

Failed photos 0/200. Mean processing time 0.68 seconds per form. Mean incorrect fields per form 0.31.

Exact matches ignore case, repeated whitespace and zero-width joiners and non-joiners after Unicode NFC normalisation. Punctuation counts. CER averages edit distance divided by reference length per field. Missed errors are wrong, unflagged fields divided by all fields in the row. Failed photos count as six flagged blanks.

| Field | Exact | CER | Flagged | Missed errors |
| --- | ---: | ---: | ---: | ---: |
| full_name | 86.50% | 1.86% | 46.50% | 3.00% |
| nic | 96.00% | — | 78.50% | 0.00% |
| date_of_birth | 97.00% | — | 28.00% | 0.00% |
| address | 90.50% | 0.54% | 30.50% | 1.00% |
| request_type | 100.00% | — | 0.00% | 0.00% |
| date | 99.00% | — | 13.00% | 0.00% |
| All | 94.83% | — | 32.75% | 0.67% |

## Exact matches by group

Strong means at least one photo effect excluding desk background reached 0.75.

| Group | Forms | full_name | nic | date_of_birth | address | request_type | date | All |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| en | 100 | 84.0% | 95.0% | 94.0% | 89.0% | 100.0% | 98.0% | 93.3% |
| si | 100 | 89.0% | 97.0% | 100.0% | 92.0% | 100.0% | 100.0% | 96.3% |
| Abhaya Libre | 57 | 87.7% | 94.7% | 100.0% | 89.5% | 100.0% | 100.0% | 95.3% |
| Caveat | 28 | 46.4% | 85.7% | 89.3% | 75.0% | 100.0% | 96.4% | 82.1% |
| Kalam | 22 | 95.5% | 95.5% | 100.0% | 90.9% | 100.0% | 100.0% | 97.0% |
| Noto Sans | 31 | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% | 100.0% |
| Noto Sans Sinhala | 43 | 90.7% | 100.0% | 100.0% | 95.3% | 100.0% | 100.0% | 97.7% |
| Patrick Hand | 19 | 100.0% | 100.0% | 84.2% | 89.5% | 100.0% | 94.7% | 94.7% |
| strong | 110 | 84.5% | 97.3% | 96.4% | 91.8% | 100.0% | 100.0% | 95.0% |
| weak | 90 | 88.9% | 94.4% | 97.8% | 88.9% | 100.0% | 97.8% | 94.6% |

## Most frequent substitutions

- `s` → `c` (7)
- `9` → `7` (5)
- `,` → `.` (4)
- `ෝ` → `ො` (3)
- `i` → `l` (2)
- `s` → `¢` (2)
- `1` → `7` (2)
- `9` → `1` (2)
- `u` → `a` (2)
- `r` → `/` (2)

## What this means for a clerk

The 200 held-out forms contained 1,200 fields. Of these, 1,138 matched and 62
would need correction. The tool flagged 393 fields, including 54 of those 62
errors. That leaves **8 unflagged errors out of 1,200 fields**. Six involved
Sinhala names and two involved addresses. The clerk should read every field,
including those without warnings. The 0.31 incorrect fields per form estimates
corrections from answer keys. We have no timing study of clerks doing the work.

Example unflagged readings from the synthetic test set, before human review

| Image | Expected | Read | Score |
| --- | --- | --- | ---: |
| 000763 | අනෝමා අමාලි රත්නායක | අනොමා අමාලි රත්නායක | 95.3% |
| 000863 | තිළිණි ජයවර්ධන | තිළිණ ජයවර්ධන | 94.5% |
| 000386 | 288/6, Colombo Road, Chilaw | 288/ 6, Colombo Road, Chilaw | 93.6% |

## Scope and reproduction

The seed-42 [manifest](../data/synthetic/manifest.csv) reserves 100 forms in
each language out of 1,000 generated photos. The pipeline was fixed before
this test. The timed run used one worker on macOS with Python 3.13 and
OMP_THREAD_LIMIT=1. Time includes image decoding, alignment and OCR. The
slowest form took 3.85 seconds. Different Tesseract builds, language packs
and hardware can change the results.

**Hand-filled photos remain unmeasured.** None were supplied. All names,
addresses, ticks and digits above were rendered by software. The digit
reader uses templates from the same six fonts as the generator. Even the
handwriting-style fonts repeat identical letter shapes. These scores cannot
predict accuracy on handwriting or on other layouts.

From the repository root, follow the [setup instructions](../README.md) and run

```sh
OMP_THREAD_LIMIT=1 python scripts/evaluate.py --images data/synthetic --split test --out reports/test
```

The command writes the computed tables and field-level CSV. The interpretation
and example errors above were added after reviewing that CSV.
