"""Train the toy risk model on a seeded synthetic dataset (run at image build time)."""
import json
import sys

import joblib
import numpy as np
from sklearn.ensemble import GradientBoostingClassifier
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import train_test_split

VERSION = "1.0.0"


def make_dataset(n: int = 2000):
    rng = np.random.default_rng(42)
    amount = rng.lognormal(mean=9, sigma=1.2, size=n)
    age = rng.integers(0, 1500, size=n)
    country = rng.random(n)
    risk = 0.00001 * amount + 0.8 * country - 0.0008 * age + rng.normal(0, 0.15, n)
    y = (risk > np.quantile(risk, 0.8)).astype(int)
    return np.column_stack([amount, age, country]), y


def main(out_dir: str) -> None:
    x, y = make_dataset()
    x_tr, x_te, y_tr, y_te = train_test_split(x, y, test_size=0.25, random_state=1)
    model = GradientBoostingClassifier(random_state=1).fit(x_tr, y_tr)
    auc = float(roc_auc_score(y_te, model.predict_proba(x_te)[:, 1]))
    joblib.dump(model, f"{out_dir}/model.joblib")
    with open(f"{out_dir}/metrics.json", "w") as f:
        json.dump({"version": VERSION, "auc": round(auc, 4), "rows": len(y)}, f)
    print(f"trained model {VERSION} auc={auc:.4f}")


if __name__ == "__main__":
    main(sys.argv[1])
