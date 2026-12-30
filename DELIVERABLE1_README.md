# DropAlert PK — Deliverable 1: Data Collection & EDA

Project scope follows `DropAlert_PK_Project_Proposal.docx`: smartphone price-drop early-warning for Pakistan.

## Included
- `scrapers/collect_data.py` — rate-limited collector with robots.txt check, local HTML cache, generic JSON-LD/card extraction.
- `scrapers/sources.json` — source switches and URLs.
- `data/raw/raw_scraped_data.csv` — schema-only placeholder (header only; **not scraped observations**).
- `notebooks/01_data_cleaning.ipynb` — types, duplicates, missing-value decisions, standardisation and 30-day target derivation.
- `notebooks/02_eda.ipynb` — Matplotlib, Seaborn, IQR outlier analysis and interactive Plotly.
- `data/clean/cleaned_phones.csv` — output schema placeholder; will be populated by cleaning notebook.

## Critical data-status note
No live source records are included in this package. The execution environment used to prepare this package had no outbound DNS/network access, so I could not honestly collect and verify 2,500 real records here. The CSVs are deliberately header-only, not fabricated data. **This package is a runnable project scaffold, not proof that the 2,500-record requirement has been met.**

## Source permissions
- PriceOye is disabled. Its published Fair Usage Policy includes automated bots/scripts among activity that may lead to account restrictions. Obtain written permission before automated collection; do not try to evade restrictions.
- UrduPoint price-change page says it checks market prices daily and lists phones whose prices changed. The collector checks `robots.txt` for each URL before fetching, but you must also review the current Terms of Service and confirm permission.
- WhatMobile is disabled until you verify its current robots.txt and terms and configure permitted URLs.
- For USD/PKR, use an official SBP downloadable dataset/API only after checking its terms and recording the exact file/endpoint and retrieval date. The notebook leaves the field missing if not collected.

## Setup
```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate
pip install -r requirements.txt
python scrapers/collect_data.py
```
The collector writes timestamped files to `data/raw/`. Inspect every output before using it. If a page layout is not detected, add a source-specific parser only after confirming the endpoint/page is permitted.

## Notebooks
Open `notebooks/01_data_cleaning.ipynb` and run all cells. Then open `notebooks/02_eda.ipynb` and run all cells. The cleaning notebook exports `data/clean/cleaned_phones.csv`.

## How to reach 2,500 real records
A record is one phone variant on one observation date. One scrape of 300 phones is only about 300 records. You need repeated observations and/or permitted historical price-change records, matched by phone variant and date. Schedule snapshots (e.g. daily) and retain source URLs/timestamps. Do not duplicate the same snapshot to inflate the count. A valid 30-day label also needs a later observed price within the next 30 days; a new project cannot infer that label from one-day data.

## Data-cleaning decisions
- Drop rows with missing observation date, phone identity, or positive current price: they cannot define an observation.
- Keep missing specs/FX/history as NaN, not zero; unknown is not zero. Imputation belongs in a model pipeline fitted on training data only.
- Remove exact same-date, same-phone, same-price, same-source duplicates; retain cross-source observations pending reconciliation.
- IQR flags are review candidates, not automatic deletions. Retain plausible flagship prices and genuine discounts; remove only verified entry/parse errors.
- `Price_Drop_30d=1` when the lowest price observed in the following 30 days is at least 5% below the current observation; `0` otherwise. If no future observation exists, label remains missing.

## Requirements
See `requirements.txt`. This deliverable intentionally does not include model training.
