"""Dashboard IDS : rejoue des flux de test CICIoT2023 comme un trafic en direct."""
import time
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
import streamlit as st

ROOT = Path(__file__).resolve().parent.parent
MODEL_PATH = ROOT / "notebooks" / "pipeline_ciciot2023.joblib"
DATA_PATH = ROOT / "dashboard" / "demo.csv"

st.set_page_config(page_title="IDS intelligent", layout="wide")


@st.cache_resource
def load_model():
    return joblib.load(MODEL_PATH)


@st.cache_data
def load_data():
    return pd.read_csv(DATA_PATH)


def predict(batch, model):
    X = batch[model["features"]]
    p_attack = model["xgb"].predict_proba(X)[:, 1]
    is_attack = p_attack > model["seuil"]

    result = pd.DataFrame({
        "Prédiction": "BenignTraffic",
        "Score attaque": p_attack,
        "Confiance type": np.nan,
        "Label réel": batch["Attack_type"].values,
    }, index=batch.index)

    if is_attack.any():
        proba = model["lgbm"].predict_proba(X[is_attack])
        result.loc[is_attack, "Prédiction"] = model["lgbm"].classes_[proba.argmax(axis=1)]
        result.loc[is_attack, "Confiance type"] = proba.max(axis=1)
    return result


st.title("IDS intelligent : XGBoost + LightGBM")
st.caption("Simulation : rejeu de flux du jeu de test CICIoT2023, pas une capture réseau en direct.")

model = load_model()
data = load_data()

batch_size = st.sidebar.slider("Flux par cycle", 5, 100, 20)
delay = st.sidebar.slider("Pause entre cycles (s)", 0.2, 3.0, 1.0)
st.sidebar.metric("Seuil XGBoost", f"{model['seuil']:.3f}")

if st.button("Démarrer la simulation", type="primary"):
    screen = st.empty()
    history = []

    for start in range(0, len(data), batch_size):
        history.append(predict(data.iloc[start:start + batch_size], model))
        seen = pd.concat(history)

        alerts = seen[seen["Prédiction"] != "BenignTraffic"]
        benign = seen["Label réel"] == "BenignTraffic"
        flagged = seen["Prédiction"] != "BenignTraffic"

        with screen.container():
            c1, c2, c3, c4 = st.columns(4)
            c1.metric("Flux analysés", len(seen))
            c2.metric("Alertes", len(alerts))
            c3.metric("FPR observé", f"{flagged[benign].mean():.2%}" if benign.any() else "-")
            c4.metric("FNR observé", f"{(~flagged[~benign]).mean():.2%}" if (~benign).any() else "-")

            left, right = st.columns([3, 2])
            left.subheader("Dernières alertes")
            left.dataframe(alerts.tail(15).iloc[::-1].round(3), width="stretch")
            right.subheader("Types détectés")
            if len(alerts):
                right.bar_chart(alerts["Prédiction"].value_counts(), horizontal=True)

        time.sleep(delay)

    st.success("Simulation terminée.")
