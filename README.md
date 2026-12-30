# DropAlert PK — Complete Project Package

**Project:** Smartphone Price Drop Early-Warning System for Pakistan  
**Course:** CS4135 Data Science Technologies  
**Repository:** https://github.com/Muteen01/Data-Science-Project

## Included
- Deliverable 1 scraper, source configuration, cleaning and EDA notebooks, and project proposal.
- Deliverable 3 Streamlit app with prediction integration, market dashboard, methodology, and error handling.
- Requirements and deployment instructions.

## Run locally (Windows PowerShell)
```powershell
py -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
streamlit run app.py
```
Open the local address printed by Streamlit, normally http://localhost:8501.

## Add the genuine project data and model
1. Put the cleaned dataset at `data/clean/cleaned_phones.csv`.
2. Put the trained Deliverable 2 artifact at `models/dropalert_model.joblib`.
3. The artifact should be a joblib dictionary with `pipeline` and `feature_columns`.
4. Test the prediction with several known phone variants and verify input feature order/types.

## Deploy publicly
1. Push this folder to the team's GitHub repository.
2. Open Streamlit Community Cloud and create an app from that repository.
3. Select `app.py` as the entry point and deploy.
4. Test the public URL in a private/incognito browser.

## Honest status of supplied work
The existing raw and cleaned CSV files were inspected and each contains **0 data rows** (only the 26-column header). No trained Deliverable 2 model artifact was present. Therefore this app is implemented and locally runnable, but real model predictions and data-driven charts cannot be demonstrated until genuine observations and a trained model are added. No fabricated records or model metrics are included.

## Academic submission checks
- The project brief requires 2,500+ records and at least 8 features unless an exception was approved.
- The target requires future observations within 30 days; do not label rows without a valid future window.
- Use a time-ordered train/test split; fit preprocessing only on training data.
- Document source permissions, dataset date range, class balance, model limitations, and measured evaluation metrics.
- Do not commit personal data, secrets, or data whose licence/terms prohibit redistribution.
