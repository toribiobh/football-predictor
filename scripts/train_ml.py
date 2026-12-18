#!/usr/bin/env python3
"""
train_ml.py — Treina modelo XGBoost para previsão 1X2 a partir de histórico CSV.

Requer: pandas, scikit-learn, xgboost.
Instalar: pip install pandas scikit-learn xgboost --break-system-packages

Uso:
    python train_ml.py --history matches.csv --out model.pkl

O CSV deve ter as colunas mínimas:
    date, home_team, away_team, home_goals, away_goals
Opcionais (melhoram o modelo):
    home_xg, away_xg, home_corners, away_corners, home_cards, away_cards

O script calcula features rolling (médias de últimos 5 jogos por time, separadas por mando),
faz split temporal, treina XGBoost com num_class=3 (0=away, 1=draw, 2=home), e salva o modelo
com calibração isotônica.
"""

import argparse
import pickle
import sys
from pathlib import Path

try:
    import pandas as pd
    import numpy as np
    from sklearn.calibration import CalibratedClassifierCV
    from sklearn.metrics import log_loss
    from sklearn.model_selection import TimeSeriesSplit
    import xgboost as xgb
except ImportError as e:
    print(f"Dependência faltando: {e}", file=sys.stderr)
    print("Instale com: pip install pandas scikit-learn xgboost --break-system-packages", file=sys.stderr)
    sys.exit(1)


def label_result(row):
    if row["home_goals"] > row["away_goals"]:
        return 2
    if row["home_goals"] < row["away_goals"]:
        return 0
    return 1


def rolling_team_features(df: pd.DataFrame, window: int = 5) -> pd.DataFrame:
    """
    Para cada jogo, calcula features baseadas nos últimos N jogos de cada time.
    Garante zero vazamento usando shift(1) antes do rolling.
    """
    df = df.sort_values("date").reset_index(drop=True)

    # Forma longa: cada jogo gera 2 linhas (uma por time)
    long_records = []
    for _, r in df.iterrows():
        long_records.append({
            "date": r["date"], "team": r["home_team"], "is_home": 1,
            "goals_for": r["home_goals"], "goals_against": r["away_goals"],
            "points": 3 if r["home_goals"] > r["away_goals"] else (1 if r["home_goals"] == r["away_goals"] else 0),
            "match_idx": r.name,
        })
        long_records.append({
            "date": r["date"], "team": r["away_team"], "is_home": 0,
            "goals_for": r["away_goals"], "goals_against": r["home_goals"],
            "points": 3 if r["away_goals"] > r["home_goals"] else (1 if r["home_goals"] == r["away_goals"] else 0),
            "match_idx": r.name,
        })
    long_df = pd.DataFrame(long_records).sort_values(["team", "date"]).reset_index(drop=True)

    # Rolling com shift(1) para evitar vazamento
    for col in ["goals_for", "goals_against", "points"]:
        long_df[f"{col}_avg{window}"] = (
            long_df.groupby("team")[col].transform(lambda s: s.shift(1).rolling(window, min_periods=1).mean())
        )

    # Reagrupa por jogo
    home_feats = long_df[long_df["is_home"] == 1].set_index("match_idx")[[
        f"goals_for_avg{window}", f"goals_against_avg{window}", f"points_avg{window}"
    ]].add_prefix("home_")
    away_feats = long_df[long_df["is_home"] == 0].set_index("match_idx")[[
        f"goals_for_avg{window}", f"goals_against_avg{window}", f"points_avg{window}"
    ]].add_prefix("away_")

    feat_df = df.join(home_feats).join(away_feats)
    return feat_df


def train(history_path: Path, out_path: Path, window: int = 5):
    df = pd.read_csv(history_path, parse_dates=["date"])

    required = {"date", "home_team", "away_team", "home_goals", "away_goals"}
    missing = required - set(df.columns)
    if missing:
        raise ValueError(f"CSV faltando colunas obrigatórias: {missing}")

    print(f"Carregados {len(df)} jogos. Calculando features rolling (janela={window})...")
    df = rolling_team_features(df, window=window)
    df["target"] = df.apply(label_result, axis=1)

    feature_cols = [c for c in df.columns if c.startswith(("home_goals_for_avg", "home_goals_against_avg",
                                                             "home_points_avg", "away_goals_for_avg",
                                                             "away_goals_against_avg", "away_points_avg"))]
    # Remove jogos com features faltantes (início da série)
    df_clean = df.dropna(subset=feature_cols).reset_index(drop=True)
    print(f"Após remover jogos sem histórico suficiente: {len(df_clean)} jogos.")

    if len(df_clean) < 100:
        print("AVISO: amostra pequena (<100 jogos). Modelo pode não ser confiável.", file=sys.stderr)

    X, y = df_clean[feature_cols].values, df_clean["target"].values

    # Validação temporal
    tscv = TimeSeriesSplit(n_splits=5)
    losses = []
    for fold, (tr, va) in enumerate(tscv.split(X), 1):
        model = xgb.XGBClassifier(
            objective="multi:softprob", num_class=3,
            n_estimators=300, max_depth=4, learning_rate=0.05,
            eval_metric="mlogloss", use_label_encoder=False, verbosity=0,
        )
        model.fit(X[tr], y[tr])
        probs = model.predict_proba(X[va])
        ll = log_loss(y[va], probs, labels=[0, 1, 2])
        losses.append(ll)
        print(f"  Fold {fold}: log-loss = {ll:.4f}")
    print(f"Log-loss médio (5-fold temporal): {np.mean(losses):.4f}")

    # Treina modelo final em todo o histórico
    print("Treinando modelo final em todo o histórico...")
    final_model = xgb.XGBClassifier(
        objective="multi:softprob", num_class=3,
        n_estimators=300, max_depth=4, learning_rate=0.05,
        eval_metric="mlogloss", use_label_encoder=False, verbosity=0,
    )
    # Para calibração, divide cronologicamente: 80% treino, 20% calibração
    split_idx = int(len(X) * 0.8)
    final_model.fit(X[:split_idx], y[:split_idx])
    calibrated = CalibratedClassifierCV(final_model, method="isotonic", cv="prefit")
    calibrated.fit(X[split_idx:], y[split_idx:])

    bundle = {
        "model": calibrated,
        "feature_cols": feature_cols,
        "window": window,
        "n_train": len(df_clean),
        "log_loss_cv": float(np.mean(losses)),
    }
    with open(out_path, "wb") as f:
        pickle.dump(bundle, f)
    print(f"Modelo salvo em {out_path}. Log-loss CV: {np.mean(losses):.4f}, n_train: {len(df_clean)}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--history", required=True, help="CSV de histórico.")
    parser.add_argument("--out", required=True, help="Caminho do modelo serializado (.pkl).")
    parser.add_argument("--window", type=int, default=5, help="Janela de rolling em jogos.")
    args = parser.parse_args()

    train(Path(args.history), Path(args.out), args.window)


if __name__ == "__main__":
    main()
