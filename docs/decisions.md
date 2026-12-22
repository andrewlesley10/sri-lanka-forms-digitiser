# Decisions

A running record of the choices made in this project and why. Newest entries are added at the bottom.

## 20 December 2026: starting choices

| Choice | Decision | Why | What it gives up |
| --- | --- | --- | --- |
| Form | Grama Niladhari character certificate request | Short, common, and its fields are the core details most other forms share. | Says nothing yet about longer or multi-page forms. |
| OCR | Tesseract with the English and Sinhala language packs, run on each field separately. See the 22 December trial below. | Small, runs offline on a laptop without a graphics card, and is simple to package in Docker. | Likely weaker on messy photos than a deep-learning engine. The second reader uses the bundled fonts. |
| Field extraction | Straighten the photo to match the blank template, then read each field from its known position and check it against patterns such as the NIC format. | The form layout is fixed, so known positions are simple and easy to measure. Straightening first handles tilted photos. | Only works for a form whose layout is known in advance. |
| Review screen | Streamlit | Fast to build in Python, which leaves more time for accuracy work. | Less control over the look and feel than a custom web page. |
| Database | SQLite | One file, no setup and no second service to run, which suits an office with no IT support. | Not suited to several clerks saving records at the same moment. |

## Fixed from the start

These follow from the constraints in the [problem brief](problem-brief.md) and are not up for trade-off:

- Everything runs offline in Docker. No data leaves the machine.
- All data in the repository is synthetic.
- A clerk reviews every record before it is saved.

## 20 December 2026: first OCR check on clean text

Before generating any data, Tesseract 5.5.6 was run on clean single lines (black on white, no photo effects) in each of the six fonts, ten made-up people per font. The script is `scripts/ocr_smoke_test.py`. This is a first look on easy input, not an accuracy result.

Exact matches out of 10:

| Font | Script | Name | Address | NIC | Date of birth |
| --- | --- | --- | --- | --- | --- |
| Noto Sans Sinhala | Sinhala, print | 10 | 10 | 10 | 10 |
| Abhaya Libre | Sinhala, print | 9 | 9 | 10 | 10 |
| Noto Sans | English, print | 10 | 10 | 10 | 10 |
| Caveat | English, handwriting style | 4 | 6 | 1 | 6 |
| Kalam | English, handwriting style | 10 | 6 | 4 | 6 |
| Patrick Hand | English, handwriting style | 10 | 4 | 1 | 9 |

The Sinhala rows ignore invisible joining characters; see the second point below.

What this shows:

- **Tesseract reads clean printed Sinhala well.** The Sinhala language pack is good enough to carry on with.
- **Tesseract adds an invisible character to Sinhala text.** It inserts a zero-width non-joiner after some letters. The text looks identical but is not equal when compared, which made half the Sinhala names look wrong at first. The pipeline must strip these before comparing or saving.
- **Digits in handwriting-style fonts are the weak point.** The NIC number was read correctly in only 1 to 4 of 10 tries, even with reading limited to digits, V and X. House numbers in addresses showed the same trouble, with 7 read as t, 5 as S and 1 as I. The NIC is the field that matters most, so this is the main thing to test on 24 December: per-field settings, the NIC validation rules as a safety net, and a deep-learning engine as the alternative.

## 22 December 2026 — alignment and recognition

The page outline was found on the first 50 training photos. Comparing the
estimated warp with the labelled page corners afterwards gave a maximum
coordinate error of about 4.1 pixels. The field crops leave a ten-pixel
margin. For tightly cropped pages, ORB matches to the blank specimen
provide a second way to estimate the warp. Both methods must also line up
the printed box borders. This helps reject unrelated sheets of paper.

`python scripts/ocr_trial.py` compared Tesseract settings on the first 20
training photos after alignment. The English group had 11 forms and the
Sinhala group had 9. These are exact field counts before the second reader.
Text covers name and address. Numbers covers NIC and both dates.

| OCR language and fields | Grayscale | Twice size | Twice size and Otsu |
| --- | ---: | ---: | ---: |
| sin+eng on English text | 16/22 | 18/22 | 17/22 |
| eng+sin on English text | 17/22 | 18/22 | 17/22 |
| sin+eng on Sinhala text | 18/18 | 17/18 | 16/18 |
| eng+sin on Sinhala text | 17/18 | 16/18 | 16/18 |
| eng on numbers in English forms | 19/33 | 21/33 | 22/33 |
| eng on numbers in Sinhala forms | 27/27 | 27/27 | 27/27 |

We kept lighting-corrected grayscale and sin+eng for free text to preserve
Sinhala detail. Tesseract uses single-line mode, except for the two-line
address. A restricted alphabet handles numeric fields. For the specimen
fonts we added a second pass comparing isolated digits with rendered glyphs
from each bundled font. It also checks the leading house number if a comma
separates it. It never uses a list of people or reads the label file. Every
change from the second pass triggers review. The script compares Tesseract
settings only. No neural OCR benchmark was run.

On the first 100 training photos, NIC exact matches rose from 67 to 97
after adding the glyph check. With that check, before adding the house
number pass, a 90% threshold missed 13 errors out of 600 fields. Raising
it to 93% missed 5 and flagged 188 fields. At 95% it missed 1 but flagged
244 fields. We chose 93% to balance missed errors and review work. Scores
are heuristics. They combine mean word confidence or tick separation,
a penalty for substitutions and a zero for invalid fields. Both the NIC
and birth date receive zero when their encoded dates disagree.

The [held-out report](../reports/accuracy.md) measures the final pipeline.
A clerk must actively approve each record. An explicit override permits
transcribing a discrepancy on the original paper. The database keeps an
override flag, original machine readings and photo for later inspection.
Rejected photos remain outside persistent app storage.
