# Features e Machine Learning

## Quando usar ML em vez de estatística

ML brilha quando você tem:
- **>500 jogos** de histórico estruturado
- **Múltiplas features** além de gols (xG, posse, finalizações, formação, desfalques)
- Necessidade de capturar **interações não-lineares** (ex: efeito de uma derrota goleada na próxima partida)

Para amostras menores ou dados limitados a placares, Poisson/Dixon-Coles geralmente empata ou supera ML.

## Features recomendadas

Para cada jogo, calcule features na **janela das partidas anteriores** (evite vazamento — nada de info do jogo a prever):

### Força e forma
- `home_goals_for_avg_last5` / `home_goals_against_avg_last5`
- `away_goals_for_avg_last5` / `away_goals_against_avg_last5`
- `home_xg_for_avg_last5` / `home_xg_against_avg_last5` (se houver xG)
- `home_points_last5` / `away_points_last5` (0-15)
- `home_form_streak` / `away_form_streak` (W/D/L codificado)

### Específicas por mando
- `home_team_home_record` (vitórias/empates/derrotas como mandante)
- `away_team_away_record`
- `home_team_home_goals_avg`
- `away_team_away_goals_avg`

### Rating absoluto
- `home_elo`, `away_elo`, `elo_diff`
- `home_league_position`, `away_league_position`
- `home_pts_per_game_season`, `away_pts_per_game_season`

### Head-to-head
- `h2h_home_wins_last5`, `h2h_draws_last5`, `h2h_away_wins_last5`
- `h2h_avg_goals_last5`

### Contextuais
- `days_rest_home`, `days_rest_away`
- `home_distance_traveled` (para visitantes, KM da viagem)
- `is_derby` (binária)
- `match_importance` (heurística: final de temporada, copa, rebaixamento)

### Externas (opcional, se disponíveis)
- Desfalques relevantes (top scorer ausente, zagueiro titular fora)
- Mudança de técnico recente
- Condições climáticas para jogos ao ar livre

## Modelos recomendados

### Para 1X2 (classificação multiclasse)
- **Regressão logística multinomial**: baseline interpretável.
- **XGBoost / LightGBM**: padrão na indústria, lida bem com features mistas. Use `objective="multi:softprob"` para sair com probabilidades.
- **Random Forest**: alternativa robusta, menos sensível a hiperparâmetros.

### Para gols (regressão)
- **Poisson regression** (GLM com link log): modelo natural para contagem.
- **XGBoost com objective `count:poisson`**: mesma família, mais flexível.

### Para placar exato
Modele `home_goals` e `away_goals` separadamente como contagens Poisson, depois construa a matriz. Combinar com Dixon-Coles via ρ estimado por correlação histórica.

## Pipeline básico (XGBoost para 1X2)

```python
import pandas as pd
import xgboost as xgb
from sklearn.model_selection import TimeSeriesSplit
from sklearn.metrics import log_loss

# 1. Carregar dados com features pré-calculadas
df = pd.read_csv("matches_with_features.csv")

# 2. Target: 0 = away win, 1 = draw, 2 = home win
df["target"] = df.apply(lambda r: 2 if r.home_goals > r.away_goals
                       else (0 if r.home_goals < r.away_goals else 1), axis=1)

# 3. Split temporal (NUNCA random shuffle em séries temporais)
features = [...]  # lista das colunas de features
X, y = df[features], df["target"]
tscv = TimeSeriesSplit(n_splits=5)

# 4. Treinar com validação temporal
model = xgb.XGBClassifier(
    objective="multi:softprob",
    num_class=3,
    n_estimators=300,
    max_depth=4,
    learning_rate=0.05,
    eval_metric="mlogloss"
)

scores = []
for train_idx, val_idx in tscv.split(X):
    model.fit(X.iloc[train_idx], y.iloc[train_idx])
    probs = model.predict_proba(X.iloc[val_idx])
    scores.append(log_loss(y.iloc[val_idx], probs))

print(f"Log-loss médio: {sum(scores)/len(scores):.4f}")
```

## Calibração

Modelos de árvore (XGBoost, RF) costumam dar probabilidades **mal calibradas** — boas no ranking, ruins no número absoluto. Aplique calibração:

```python
from sklearn.calibration import CalibratedClassifierCV
calibrated = CalibratedClassifierCV(model, method="isotonic", cv="prefit")
calibrated.fit(X_calib, y_calib)
```

Verifique calibração plotando confiabilidade: probabilidade prevista vs frequência observada em buckets. Para um modelo bem calibrado, a curva deve ficar próxima da diagonal.

## Comparação com Poisson

Em datasets grandes (>2000 jogos) com features ricas, XGBoost calibrado tipicamente bate Poisson em **0.005 a 0.015 de log-loss** — ganho real mas modesto. Em datasets pequenos, Poisson empata ou ganha.

Recomendação: **ensemble**. Média ponderada das probabilidades (60% Dixon-Coles + 40% XGBoost calibrado, por exemplo) costuma superar qualquer modelo isolado.

## Cuidados éticos e de overfitting

- **Vazamento de dados**: nunca use info do futuro (ex: rating Elo após o jogo). Calcule features só com dados disponíveis antes do kickoff.
- **Split temporal obrigatório**: random shuffle inflaciona métricas falsamente.
- **Overfitting em ligas pequenas**: cuidado com Brasileirão Série B, MLS, etc. Use regularização forte.
- **Drift de mercado**: modelos treinados em dados pré-2020 podem estar defasados por mudanças no jogo (pressão alta, posse vs transição).
