"""streamlit run app/streamlit_app.py"""
import os
from pathlib import Path

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from who_pays_back.app_data import is_synthetic, load_result
from who_pays_back.labels import DEFAULT_DEFINITION
from who_pays_back.loss import basis

OUTPUTS = Path(__file__).resolve().parents[1] / "outputs"
DEFAULT = OUTPUTS / "demo" / "result.json"
RUNS = {"SBA loans, crisis test (2006-07)": OUTPUTS / "sba" / "crisis" / "result.json",
        "SBA loans, calm test (2016)": OUTPUTS / "sba" / "calm" / "result.json", "Synthetic demo": DEFAULT}

st.title("Who pays back?")
chosen = os.environ.get("WHO_PAYS_BACK_RESULT")
if chosen is None:
    available = {k: p for k, p in RUNS.items() if p.is_file()} or {"Synthetic demo": DEFAULT}
    chosen = available[st.sidebar.selectbox("Run", list(available))]
try:
    result = load_result(chosen)
except (FileNotFoundError, ValueError) as error:
    st.error(str(error))
    st.stop()

if is_synthetic(result):
    st.warning("SYNTHETIC data: not evidence about real mortgages.")
elif result.get("rights"):
    st.info(f"{result['source']} ({result['rights']}).")
else:
    st.error("PRIVATE: not marked synthetic. Local use only; do not publish or share.")
cohorts = result["settings"]["cohorts"]
st.caption(f"Test cohort {cohorts['test'][0]} to {cohorts['test'][1]}. {result.get('definition', DEFAULT_DEFINITION)} "
           f"{result.get('loss_basis', basis(result['settings']['lgd_assumed']))}")
name = st.selectbox("Model", list(result["models"]))
model = result["models"][name]
st.subheader(f"Calibration by bucket (rating: {model['rating']})")
table = pd.DataFrame(model["buckets"])
table["holm_p"] = model["holm_p"]
table["el_usd"] = model["el"]["by_bucket"]
st.dataframe(table.drop(columns="ci"), hide_index=True)
st.caption("Verdicts use the unadjusted p-value of each bucket; holm_p is adjusted for testing "
           "ten buckets and is for information only.")

filled = table[table["n"] > 0]
rate = filled["default_rate"].astype(float)
bounds = pd.DataFrame(filled["ci"].tolist(), index=filled.index)
chart = go.Figure(go.Scatter(
    x=filled["pd_mean"], y=rate, mode="markers", name="buckets",
    error_y={"type": "data", "symmetric": False, "array": bounds[1] - rate,
             "arrayminus": rate - bounds[0]}))
top = float(max(bounds[1].max(), filled["pd_mean"].max()))
chart.add_scatter(x=[0, top], y=[0, top], mode="lines", name="perfect calibration")
chart.update_layout(xaxis_title="Mean predicted PD", yaxis_title="Observed default rate (95% CI)")
st.plotly_chart(chart)

st.subheader("Champion against challenger (same test loans)")
st.dataframe(pd.DataFrame(
    {n: {k: m[k] for k in ("auc", "gini", "ks", "psi", "rating")}
     | {"expected_loss_usd": m["el"]["total"]} for n, m in result["models"].items()}).T)

if "checks" in result:
    checks = result["checks"]
    st.subheader("Level against ranking")
    one, two, three = st.columns(3)
    one.metric("Predicted default rate", f"{checks['predicted_rate']:.2%}")
    two.metric("Observed default rate", f"{checks['actual_rate']:.2%}")
    three.metric("Observed / predicted", f"{checks['actual_over_predicted']:.1f}x")
    leak = checks["leakage"]
    st.caption(f"Leakage check: adding '{leak['field']}', which is rewritten after the outcome, moves AUC from "
               f"{leak['auc_without']:.3f} to {leak['auc_with']:.3f}. It is excluded from the model.")
