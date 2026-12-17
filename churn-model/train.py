"""Прогноз оттока клиентов на синтетических данных."""
import joblib
import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import classification_report, roc_auc_score
from sklearn.model_selection import train_test_split
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

def make_data(n: int = 5000, seed: int = 42) -> pd.DataFrame:
    rng = np.random.default_rng(seed)
    df = pd.DataFrame({
        "months": rng.integers(1, 72, n),
        "monthly_fee": rng.uniform(10, 120, n),
        "support_calls": rng.poisson(1.5, n),
    })
    z = -0.05 * df.months + 0.02 * df.monthly_fee + 0.6 * df.support_calls - 0.8
    df["churn"] = (rng.random(n) < 1 / (1 + np.exp(-z))).astype(int)
    return df

def train(df: pd.DataFrame):
    x, y = df.drop(columns="churn"), df.churn
    x_tr, x_te, y_tr, y_te = train_test_split(x, y, test_size=0.2, stratify=y, random_state=42)
    model = make_pipeline(StandardScaler(), LogisticRegression()).fit(x_tr, y_tr)
    auc = roc_auc_score(y_te, model.predict_proba(x_te)[:, 1])
    print(classification_report(y_te, model.predict(x_te)))
    return model, auc

if __name__ == "__main__":
    model, auc = train(make_data())
    print(f"ROC AUC: {auc:.3f}")
    joblib.dump(model, "model.joblib")
