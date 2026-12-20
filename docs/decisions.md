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
