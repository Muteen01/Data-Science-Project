from pathlib import Path
import joblib
import numpy as np
import pandas as pd
import plotly.express as px
import streamlit as st

ROOT = Path(__file__).resolve().parent
DATA_FILE = ROOT / "data" / "clean" / "cleaned_phones.csv"
MODEL_FILE = ROOT / "models" / "dropalert_model.joblib"
TARGET = "Price_Drop_30d"

st.set_page_config(page_title="DropAlert PK", page_icon="📉", layout="wide")
st.markdown("""
<style>
.stApp {background:#f5f7fb}
.block-container {max-width:1450px;padding-top:1.4rem}
.hero {padding:1.55rem 1.8rem;border-radius:18px;background:linear-gradient(115deg,#101b35,#17466c);color:#fff;margin-bottom:1rem}
.hero h1 {color:#fff;font-size:2.25rem;margin:0}
.hero p {color:#d8e7f6;margin:.45rem 0 0}
div[data-testid="stMetric"] {background:white;border:1px solid #e5eaf1;padding:12px 15px;border-radius:12px}
.note {padding:1rem;border-radius:12px;background:#fff7e6;border:1px solid #f0d28c;color:#674b12}
</style>
<div class="hero"><h1>📉 DropAlert PK</h1>
<p>Smartphone price-drop early-warning system for Pakistan</p></div>
""", unsafe_allow_html=True)
st.caption("CS4135 · Data Science Technologies · 30-day price-drop classification")

@st.cache_data
def get_data(path, mtime):
    p = Path(path)
    if not p.exists():
        return pd.DataFrame()
    try:
        d = pd.read_csv(p)
        if "Observation_Date" in d:
            d["Observation_Date"] = pd.to_datetime(d["Observation_Date"], errors="coerce")
        return d
    except Exception:
        return pd.DataFrame()

@st.cache_resource
def get_model(path, mtime):
    p = Path(path)
    if not p.exists():
        return None
    try:
        return joblib.load(p)
    except Exception:
        return None

df = get_data(str(DATA_FILE), DATA_FILE.stat().st_mtime if DATA_FILE.exists() else 0)
artifact = get_model(str(MODEL_FILE), MODEL_FILE.stat().st_mtime if MODEL_FILE.exists() else 0)
has_rows = not df.empty
has_model = artifact is not None
with st.sidebar:
    st.title("DropAlert PK")
    page = st.radio("Navigate", ["Prediction", "Market dashboard", "Methodology & limitations"])
    st.divider()
    st.caption("Project: Smartphone price-drop early warning")
    st.caption("Target: ≥5% fall within next 30 days")

if not has_rows:
    st.markdown('<div class="note"><b>Dataset status: waiting for real observations.</b><br>'
                'The provided Deliverable 1 CSV currently has headers but zero data rows. '
                'Add your genuine cleaned observations to <code>data/clean/cleaned_phones.csv</code>. '
                'No synthetic records are presented as collected market data.</div>', unsafe_allow_html=True)

if page == "Prediction":
    st.subheader("Predict a phone's 30-day price-drop risk")
    if not has_rows:
        st.info("Prediction controls will activate when the cleaned dataset contains real phone observations.")
    elif not has_model:
        st.warning("The trained Deliverable 2 model is not present yet. Add `models/dropalert_model.joblib` to activate predictions.")
    else:
        needed = {"Brand", "Model_Name", "Current_Price_PKR"}
        if not needed.issubset(df.columns):
            st.error("Dataset is missing required phone identity/price columns.")
        else:
            work = df.dropna(subset=["Brand", "Model_Name", "Current_Price_PKR"]).copy()
            if work.empty:
                st.warning("No valid phone rows are available.")
            else:
                brands = sorted(work.Brand.astype(str).unique())
                brand = st.selectbox("Brand", brands)
                bdf = work[work.Brand.astype(str) == brand]
                names = sorted(bdf.Model_Name.astype(str).unique())
                model_name = st.selectbox("Phone model / variant", names)
                options = bdf[bdf.Model_Name.astype(str) == model_name].copy()
                if "Observation_Date" in options:
                    options = options.sort_values("Observation_Date")
                row = options.iloc[-1]
                c1,c2,c3 = st.columns(3)
                c1.metric("Current listed price", f"PKR {float(row.Current_Price_PKR):,.0f}")
                c2.metric("RAM", f"{row.get('RAM_GB','N/A')} GB" if pd.notna(row.get("RAM_GB",np.nan)) else "N/A")
                c3.metric("Storage", f"{row.get('Storage_GB','N/A')} GB" if pd.notna(row.get("Storage_GB",np.nan)) else "N/A")
                if st.button("Calculate price-drop risk", type="primary", use_container_width=True):
                    try:
                        pipe = artifact["pipeline"] if isinstance(artifact,dict) else artifact
                        cols = artifact.get("feature_columns") if isinstance(artifact,dict) else None
                        x = pd.DataFrame([row])
                        if not cols:
                            raise ValueError("Model bundle must specify feature_columns so the app can reproduce training inputs.")
                        missing = [c for c in cols if c not in x.columns]
                        if missing:
                            raise ValueError("Missing model input columns: " + ", ".join(missing))
                        x = x[cols]
                        pred = int(pipe.predict(x)[0])
                        probs = pipe.predict_proba(x)[0] if hasattr(pipe,"predict_proba") else None
                        classes = list(getattr(pipe,"classes_",[0,1]))
                        prob = float(probs[classes.index(1)]) if probs is not None and 1 in classes else None
                        if pred == 1:
                            st.success("Drop likely — predicted price decrease of at least 5% within 30 days.")
                        else:
                            st.info("Drop unlikely — the model does not predict a decrease of at least 5% within 30 days.")
                        if prob is not None:
                            st.metric("Estimated probability of price drop", f"{prob:.1%}")
                        st.caption("This is a statistical estimate, not a guarantee. Check the model's evaluation results and data coverage before relying on it.")
                    except Exception as e:
                        st.error(f"Prediction could not be generated: {e}")

elif page == "Market dashboard":
    st.subheader("Market insights")
    if not has_rows:
        st.info("Dashboard charts will be generated from the genuine cleaned dataset once it is populated.")
    else:
        a,b,c = st.columns(3)
        a.metric("Observations", f"{len(df):,}")
        b.metric("Brands", f"{df.Brand.nunique():,}" if "Brand" in df else "N/A")
        c.metric("Phone variants", f"{df.Model_Name.nunique():,}" if "Model_Name" in df else "N/A")
        if {"Observation_Date","Current_Price_PKR"}.issubset(df.columns):
            t = df.dropna(subset=["Observation_Date","Current_Price_PKR"]).groupby("Observation_Date",as_index=False).Current_Price_PKR.median()
            if len(t):
                st.plotly_chart(px.line(t,x="Observation_Date",y="Current_Price_PKR",title="Median observed phone price over time",labels={"Current_Price_PKR":"Median price (PKR)"}),use_container_width=True)
        if {"Brand","Current_Price_PKR"}.issubset(df.columns):
            t = df.dropna(subset=["Brand","Current_Price_PKR"]).groupby("Brand",as_index=False).Current_Price_PKR.median().sort_values("Current_Price_PKR",ascending=False)
            if len(t):
                st.plotly_chart(px.bar(t,x="Brand",y="Current_Price_PKR",title="Median listed price by brand",labels={"Current_Price_PKR":"Median price (PKR)"}),use_container_width=True)
        if TARGET in df:
            t = df[TARGET].dropna().value_counts().rename_axis("Outcome").reset_index(name="Records")
            if len(t):
                t["Outcome"] = t["Outcome"].map({0:"Drop unlikely",1:"Drop likely"}).fillna(t["Outcome"].astype(str))
                st.plotly_chart(px.pie(t,names="Outcome",values="Records",title="Target class distribution"),use_container_width=True)
        st.dataframe(df.head(100),use_container_width=True)

else:
    st.subheader("Methodology")
    st.markdown("""
**Problem.** Smartphone prices in Pakistan fluctuate due to new launches, exchange-rate movement,
promotions and stock availability. DropAlert PK estimates whether a selected phone's price is likely
to fall by at least 5% in the next 30 days.

**Target definition.** `Price_Drop_30d = 1` if the lowest observed price in the 30 days after an
observation is at least 5% below that observation's price; otherwise `0`. Rows without a valid
future observation must remain unlabeled.

**Planned sources.** PriceOye (current listings/specifications), UrduPoint (price-change history),
WhatMobile (specifications and launch details), and an allowed official/public USD–PKR data source.
Use only sources whose current robots.txt and terms permit the collection method.

**Limitations.**
- Sparse or stale observations can miss real price movements.
- Phone variants may be mismatched across sources.
- Promotions, supply shocks, currency changes and new launches can cause unexpected movement.
- Predictions are not guarantees and should not be used as financial advice.
- The model should be evaluated on later dates than its training data to avoid time leakage.
    """)
    st.info("The final report should state the actual dataset size, date range, source permissions, selected model and measured test metrics. Do not fill these with invented values.")
