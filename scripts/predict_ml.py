#!/usr/bin/env python3
"""
predict_ml.py — Inferência 1X2 usando modelo XGBoost calibrado treinado por train_ml.py.

Uso:
    python predict_ml.py --model model.pkl --features features.json

features.json deve conter os campos calculados a partir do histórico recente dos times,
no mesmo schema das features de treino:
{
  "home_goals_for_avg5": 1.8,
  "home_goals_against_avg5": 0.9,
  "home_points_avg5": 2.2,
  "away_goals_for_avg5": 1.4,
  "away_goals_against_avg5": 1.3,
  "away_points_avg5": 1.6
}
"""

import argparse
import json
import pickle
import sys
from pathlib import Path

try:
    import numpy as np
except ImportError:
    print("numpy não instalado. Instale com: pip install numpy --break-system-packages", file=sys.stderr)
    sys.exit(1)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--model", required=True, help="Modelo .pkl salvo por train_ml.py")
    parser.add_argument("--features", required=True, help="JSON com features do jogo a prever")
    args = parser.parse_args()

    with open(args.model, "rb") as f:
        bundle = pickle.load(f)

    with open(args.features, "r", encoding="utf-8") as f:
        feats = json.load(f)

    feature_cols = bundle["feature_cols"]
    missing = [c for c in feature_cols if c not in feats]
    if missing:
        print(f"Erro: features faltando no JSON: {missing}", file=sys.stderr)
        sys.exit(1)

    X = np.array([[feats[c] for c in feature_cols]])
    probs = bundle["model"].predict_proba(X)[0]
    # 0 = away, 1 = draw, 2 = home
    result = {
        "method": "xgboost_calibrated",
        "model_metadata": {
            "n_train": bundle["n_train"],
            "log_loss_cv": bundle["log_loss_cv"],
            "window": bundle["window"],
        },
        "probabilities": {
            "home": round(float(probs[2]) * 100, 1),
            "draw": round(float(probs[1]) * 100, 1),
            "away": round(float(probs[0]) * 100, 1),
        },
        "fair_odds": {
            "home": round(1 / float(probs[2]), 3) if probs[2] > 0 else None,
            "draw": round(1 / float(probs[1]), 3) if probs[1] > 0 else None,
            "away": round(1 / float(probs[0]), 3) if probs[0] > 0 else None,
        },
    }
    print(json.dumps(result, indent=2, ensure_ascii=False))


if __name__ == "__main__":
    main()
