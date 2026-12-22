# Sri Lanka forms digitiser

An offline clerk review tool for a bilingual Grama Niladhari character certificate request. It turns a photo of the [specimen form](assets/template/blank.png) into a searchable, human-approved record.

![A Sinhala form alongside the six editable fields and a warning on the NIC](docs/review.png)

## The workflow

A clerk who retypes a paper request has to catch mistakes while copying names, addresses and identity numbers. This prototype keeps the paper check and pre-fills the six fields. It supports English and Sinhala on one fixed layout. See the [problem brief](docs/problem-brief.md) for the assumptions that still need checking with clerks.

1. Upload a JPEG or PNG. Try [a Sinhala sample](data/sample/images/000001.jpg) or [an English sample](data/sample/images/000008.jpg).
2. Compare the crops with each input. Correct errors, including any fields without warnings. Invalid dates, missing fields or an NIC mismatch block approval unless you explicitly override the warning.
3. Select **Approve and save**. In **Saved records**, search by part of a name or NIC, open the saved photo or export the current results as a UTF-8 CSV.

## Run with Docker

From the repository root, build once with internet access. Subsequent starts use the local image.

```sh
docker compose build
docker compose up --no-build
```

Open [the local register](http://127.0.0.1:8501). The service binds to the loopback interface. The named volume `digitiser-data` holds the database and approved images across restarts. Use `docker compose down` to stop it. Removing the volume deletes those records.

To run the reader with networking disabled after the build, use

```sh
docker run --rm -i --network none sri-lanka-forms-digitiser:local \
  python -m digitiser.pipeline /dev/stdin < data/sample/images/000001.jpg
```

## How it works

OpenCV finds the paper outline or matches printed features against the blank form. It flattens the page, checks the box borders and evens out shadows. Tesseract reads each crop with English and Sinhala language packs. The request type comes from ink inside the tick boxes.

A second pass compares isolated digits with the bundled fonts. Readings changed by that pass are flagged. Validation checks both NIC formats, the encoded birth date and calendar dates. It cannot verify an identity or check digit. Streamlit handles review and SQLite stores the approved values, original OCR, override flag, photo path and timestamp. See the [trial and decisions](docs/decisions.md).

## Results and limits

The [accuracy report](reports/accuracy.md) covers 200 held-out synthetic photos, evenly split by language. Mean processing time was 0.68 seconds per form on the test machine. The reader averaged **0.31 incorrect fields per form** and flagged **32.75%** of all fields.

| Field | Exact match | Wrong without a warning |
| --- | ---: | ---: |
| Name | 86.50% | 3.00% |
| NIC | 96.00% | 0.00% |
| Date of birth | 97.00% | 0.00% |
| Address | 90.50% | 1.00% |
| Request type | 100.00% | 0.00% |
| Request date | 99.00% | 0.00% |
| **All fields** | **94.83%** | **0.67%** |

Six of the eight missed errors were Sinhala names. The font matcher also benefits from knowing the fonts used for generation. **Hand-filled photos have not been evaluated.** Tamil, other layouts and real handwriting are outside this version.

Use fictional details only. The specimen is an original test layout. The app has no login or built-in encryption. Treat local storage and exported files as sensitive. Streamlit usage reporting is disabled. The next step before considering office use is a separate trial with hand-filled specimens and clerk feedback on the warning rate.

## Develop and reproduce

Use Python 3.11+ and Tesseract with `eng` and `sin` installed. On Debian or Ubuntu the packages are `tesseract-ocr tesseract-ocr-eng tesseract-ocr-sin`. Keep the editable install so the package can find the repository assets.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e ".[dev,app]"
python -m pytest -q
python -m digitiser.pipeline data/sample/images/000001.jpg
streamlit run src/digitiser/app/main.py
```

The native app stores records under `./storage` unless you set `DIGITISER_DATA`. The CLI writes JSON to stdout and saves nothing.

Ten training examples and the split manifest are included. For the full dataset, the generator writes photos, answer keys and the manifest under the chosen output directory. Generation replaces matching files. Use an empty folder for a new run.

```sh
python -m digitiser.datagen.generate --n 1000 --seed 42 --out data/synthetic
python scripts/ocr_trial.py
python scripts/evaluate.py --images data/synthetic --split train --out reports/train
OMP_THREAD_LIMIT=1 python scripts/evaluate.py --images data/synthetic --split test --out reports/test
```

Use the 800 training photos for development. Reserve the 200 test photos for final measurement. To check the included samples alone, run `python scripts/evaluate.py --images data/sample --out reports/sample`.

For a separate paper trial, run `python scripts/prepare_cards.py` in a checkout without an existing `data/real` set. Print `data/real/cards.html` and blank specimens at A4 size. Copy the fictional details by hand, save photos such as `data/real/images/real_001.jpg` and check the matching label against the paper. Run `python scripts/evaluate.py --images data/real --out reports/real` to score those photos separately.
