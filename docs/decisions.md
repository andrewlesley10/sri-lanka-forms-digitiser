# Decisions

A running record of the choices made in this project and why. Newest entries are added at the bottom.

## 20 December 2026: starting choices

| Choice | Decision | Why | What it gives up |
| --- | --- | --- | --- |
| Form | Grama Niladhari character certificate request | Short, common, and its fields are the core details most other forms share. | Says nothing yet about longer or multi-page forms. |
| OCR | Tesseract with the English and Sinhala language packs, run on each field separately. **Provisional until 24 December.** | Small, runs offline on a laptop without a graphics card, and is simple to package in Docker. | Likely weaker on messy photos than a deep-learning engine. It will be compared against one on 24 December. |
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
