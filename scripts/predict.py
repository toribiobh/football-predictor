#!/usr/bin/env python3
"""
predict.py — Cálculo de previsões via Poisson, Dixon-Coles, Elo e ensemble.

Uso:
    python predict.py --method poisson --input dados.json
    python predict.py --method dixon_coles --input dados.json --rho -0.13
    python predict.py --method elo --input dados.json
    python predict.py --method ensemble --input dados.json

Schema do JSON de entrada — ver assets/sample_input.json:
{
  "home_team": "Flamengo",
  "away_team": "Palmeiras",
  "league_avg_home_goals": 1.42,
  "league_avg_away_goals": 1.08,
  "home": {
    "goals_scored_home_avg": 1.85,
    "goals_conceded_home_avg": 0.95,
    "elo": 1780
  },
  "away": {
    "goals_scored_away_avg": 1.45,
    "goals_conceded_away_avg": 1.20,
    "elo": 1750
  },
  "elo_home_advantage": 85,
  "max_goals": 6,
  "market_odds": {
    "home": 2.10,
    "draw": 3.40,
    "away": 3.60,
    "over_2_5": 1.85,
    "btts_yes": 1.70
  }
}

market_odds é opcional; se fornecido, value bets são identificadas.
"""

import argparse
import json
import math
import sys
from typing import Dict, Tuple


def poisson_pmf(lam: float, k: int) -> float:
    """Probabilidade de k eventos numa Poisson com média lam."""
    if lam <= 0:
        return 1.0 if k == 0 else 0.0
    return math.exp(-lam) * (lam ** k) / math.factorial(k)


def compute_lambdas(data: dict) -> Tuple[float, float]:
    """Calcula gols esperados para mandante e visitante via força de ataque/defesa."""
    home = data["home"]
    away = data["away"]
    lg_home = data["league_avg_home_goals"]
    lg_away = data["league_avg_away_goals"]

    # Força de ataque/defesa relativa à média da liga
    home_attack = home["goals_scored_home_avg"] / lg_home
    home_defense = home["goals_conceded_home_avg"] / lg_away
    away_attack = away["goals_scored_away_avg"] / lg_away
    away_defense = away["goals_conceded_away_avg"] / lg_home

    lambda_home = home_attack * away_defense * lg_home
    lambda_away = away_attack * home_defense * lg_away

    return lambda_home, lambda_away


def adjust_lambdas_by_elo(data: dict, lam_h: float, lam_a: float, alpha: float = 0.15) -> Tuple[float, float]:
    """Ajusta lambdas usando diferença de Elo para incluir força global."""
    if "elo" not in data["home"] or "elo" not in data["away"]:
        return lam_h, lam_a
    H = data.get("elo_home_advantage", 70)
    diff = data["home"]["elo"] - data["away"]["elo"] + H
    factor = diff / 400.0
    return lam_h * (1 + alpha * factor), lam_a * (1 - alpha * factor)


def score_matrix(lam_h: float, lam_a: float, max_goals: int) -> list:
    """Matriz [max_goals+1 x max_goals+1] com P(i, j) sob independência Poisson."""
    m = [[0.0] * (max_goals + 1) for _ in range(max_goals + 1)]
    for i in range(max_goals + 1):
        for j in range(max_goals + 1):
            m[i][j] = poisson_pmf(lam_h, i) * poisson_pmf(lam_a, j)
    return m


def apply_dixon_coles(matrix: list, lam_h: float, lam_a: float, rho: float) -> list:
    """Aplica ajuste tau de Dixon-Coles aos placares baixos."""
    adj = [row[:] for row in matrix]
    adj[0][0] *= (1 - lam_h * lam_a * rho)
    adj[0][1] *= (1 + lam_h * rho)
    adj[1][0] *= (1 + lam_a * rho)
    adj[1][1] *= (1 - rho)
    # Renormaliza
    total = sum(sum(row) for row in adj)
    return [[v / total for v in row] for row in adj]


def derive_1x2(matrix: list) -> Dict[str, float]:
    """Soma a matriz em P(home), P(draw), P(away)."""
    n = len(matrix)
    p_home = sum(matrix[i][j] for i in range(n) for j in range(n) if i > j)
    p_draw = sum(matrix[i][i] for i in range(n))
    p_away = sum(matrix[i][j] for i in range(n) for j in range(n) if i < j)
    total = p_home + p_draw + p_away
    return {"home": p_home / total, "draw": p_draw / total, "away": p_away / total}


def derive_over_under(matrix: list, line: float = 2.5) -> Dict[str, float]:
    n = len(matrix)
    over = sum(matrix[i][j] for i in range(n) for j in range(n) if (i + j) > line)
    return {"over": over, "under": 1 - over}


def derive_btts(matrix: list) -> Dict[str, float]:
    n = len(matrix)
    yes = sum(matrix[i][j] for i in range(n) for j in range(n) if i >= 1 and j >= 1)
    return {"yes": yes, "no": 1 - yes}


def top_scores(matrix: list, top_n: int = 5) -> list:
    n = len(matrix)
    scores = [(i, j, matrix[i][j]) for i in range(n) for j in range(n)]
    scores.sort(key=lambda x: -x[2])
    return scores[:top_n]


def elo_probability(data: dict) -> Dict[str, float]:
    """Probabilidades 1X2 a partir do Elo com calibração heurística para empate."""
    if "elo" not in data["home"] or "elo" not in data["away"]:
        raise ValueError("Método 'elo' exige campo 'elo' em home e away.")
    H = data.get("elo_home_advantage", 70)
    diff = data["home"]["elo"] - data["away"]["elo"] + H
    p_home_vs_away = 1.0 / (1.0 + 10 ** (-diff / 400.0))
    # Heurística: probabilidade de empate decresce quando diff aumenta em módulo.
    # Calibração baseada em ligas europeias: empate típico ~27%, decai para ~18% em jogos desbalanceados.
    p_draw = 0.27 * math.exp(-((diff / 400.0) ** 2) * 0.5)
    # Normaliza
    p_home = p_home_vs_away * (1 - p_draw)
    p_away = (1 - p_home_vs_away) * (1 - p_draw)
    return {"home": p_home, "draw": p_draw, "away": p_away}


def odds_from_prob(p: float) -> float:
    return float("inf") if p <= 0 else round(1.0 / p, 3)


def find_value_bets(model_probs: Dict[str, float], market_odds: Dict[str, float]) -> list:
    """Identifica apostas com edge positivo."""
    market_map = {
        "home": ("Casa vence", model_probs.get("home")),
        "draw": ("Empate", model_probs.get("draw")),
        "away": ("Visitante vence", model_probs.get("away")),
        "over_2_5": ("Over 2.5", model_probs.get("over_2_5")),
        "under_2_5": ("Under 2.5", model_probs.get("under_2_5")),
        "btts_yes": ("BTTS Sim", model_probs.get("btts_yes")),
        "btts_no": ("BTTS Não", model_probs.get("btts_no")),
    }
    bets = []
    for key, odd in market_odds.items():
        if key not in market_map or market_map[key][1] is None:
            continue
        name, p_model = market_map[key]
        edge = p_model * odd - 1
        if edge > 0:
            # Kelly quarto
            kelly_full = edge / (odd - 1) if odd > 1 else 0
            kelly_quarter = kelly_full * 0.25
            bets.append({
                "market": name,
                "odd": odd,
                "prob_model": round(p_model * 100, 1),
                "prob_implied": round(100 / odd, 1),
                "edge_pct": round(edge * 100, 1),
                "kelly_quarter_stake_pct": round(kelly_quarter * 100, 2),
            })
    bets.sort(key=lambda b: -b["edge_pct"])
    return bets


def predict(data: dict, method: str, rho: float = -0.13) -> dict:
    max_goals = data.get("max_goals", 6)
    result = {
        "match": f"{data['home_team']} vs {data['away_team']}",
        "method": method,
    }

    if method in ("poisson", "dixon_coles", "ensemble"):
        lam_h, lam_a = compute_lambdas(data)
        if method == "ensemble":
            lam_h, lam_a = adjust_lambdas_by_elo(data, lam_h, lam_a)
        matrix = score_matrix(lam_h, lam_a, max_goals)
        if method in ("dixon_coles", "ensemble"):
            matrix = apply_dixon_coles(matrix, lam_h, lam_a, rho)

        probs_1x2 = derive_1x2(matrix)
        ou = derive_over_under(matrix, 2.5)
        btts = derive_btts(matrix)
        top = top_scores(matrix, 5)

        result["expected_goals"] = {"home": round(lam_h, 3), "away": round(lam_a, 3)}
        result["probabilities"] = {
            "home": round(probs_1x2["home"] * 100, 1),
            "draw": round(probs_1x2["draw"] * 100, 1),
            "away": round(probs_1x2["away"] * 100, 1),
        }
        result["fair_odds"] = {
            "home": odds_from_prob(probs_1x2["home"]),
            "draw": odds_from_prob(probs_1x2["draw"]),
            "away": odds_from_prob(probs_1x2["away"]),
        }
        result["top_scores"] = [
            {"score": f"{i}-{j}", "probability_pct": round(p * 100, 2)} for i, j, p in top
        ]
        result["over_under_2_5"] = {
            "over_pct": round(ou["over"] * 100, 1),
            "under_pct": round(ou["under"] * 100, 1),
        }
        result["btts"] = {
            "yes_pct": round(btts["yes"] * 100, 1),
            "no_pct": round(btts["no"] * 100, 1),
        }

    if method == "elo":
        elo_probs = elo_probability(data)
        result["probabilities"] = {k: round(v * 100, 1) for k, v in elo_probs.items()}
        result["fair_odds"] = {k: odds_from_prob(v) for k, v in elo_probs.items()}
        result["note"] = "Elo puro não estima placar nem mercados de gols. Para isso, use ensemble."

    if method == "ensemble" and "elo" in data["home"] and "elo" in data["away"]:
        elo_probs = elo_probability(data)
        # Mistura: 60% Dixon-Coles + 40% Elo
        mixed = {
            "home": 0.6 * (result["probabilities"]["home"] / 100) + 0.4 * elo_probs["home"],
            "draw": 0.6 * (result["probabilities"]["draw"] / 100) + 0.4 * elo_probs["draw"],
            "away": 0.6 * (result["probabilities"]["away"] / 100) + 0.4 * elo_probs["away"],
        }
        total = sum(mixed.values())
        mixed = {k: v / total for k, v in mixed.items()}
        result["elo_probabilities"] = {k: round(v * 100, 1) for k, v in elo_probs.items()}
        result["dixon_coles_probabilities"] = result["probabilities"].copy()
        result["probabilities"] = {k: round(v * 100, 1) for k, v in mixed.items()}
        result["fair_odds"] = {k: odds_from_prob(v) for k, v in mixed.items()}
        result["ensemble_weights"] = {"dixon_coles": 0.6, "elo": 0.4}

    # Value bets, se odds de mercado fornecidas
    if "market_odds" in data and "probabilities" in result:
        probs_for_value = {k: v / 100 for k, v in result["probabilities"].items()}
        if "over_under_2_5" in result:
            probs_for_value["over_2_5"] = result["over_under_2_5"]["over_pct"] / 100
            probs_for_value["under_2_5"] = result["over_under_2_5"]["under_pct"] / 100
        if "btts" in result:
            probs_for_value["btts_yes"] = result["btts"]["yes_pct"] / 100
            probs_for_value["btts_no"] = result["btts"]["no_pct"] / 100
        result["value_bets"] = find_value_bets(probs_for_value, data["market_odds"])

    return result


def main():
    parser = argparse.ArgumentParser(description="Previsão de jogos de futebol via modelos estatísticos.")
    parser.add_argument("--method", required=True,
                        choices=["poisson", "dixon_coles", "elo", "ensemble"],
                        help="Método de previsão.")
    parser.add_argument("--input", required=True, help="Caminho do JSON de entrada.")
    parser.add_argument("--rho", type=float, default=-0.13, help="Parâmetro rho do Dixon-Coles.")
    parser.add_argument("--pretty", action="store_true", help="Imprimir JSON formatado.")
    args = parser.parse_args()

    with open(args.input, "r", encoding="utf-8") as f:
        data = json.load(f)

    try:
        result = predict(data, args.method, args.rho)
    except Exception as e:
        print(f"Erro: {e}", file=sys.stderr)
        sys.exit(1)

    if args.pretty:
        print(json.dumps(result, indent=2, ensure_ascii=False))
    else:
        print(json.dumps(result, ensure_ascii=False))


if __name__ == "__main__":
    main()
