# Football Predictor

Previsão de jogos de futebol com modelos estatísticos: Poisson, Dixon-Coles, Elo e um ensemble entre eles, mais um modelo de machine learning com XGBoost.

Recebe as médias de gols dos times, o rating Elo e, se quiser, as odds do mercado. Devolve probabilidades de vitória, empate e derrota, gols esperados, placares mais prováveis, Over/Under 2.5, ambos marcam e apostas de valor.

## Como rodar

```bash
pip install -r requirements.txt
python scripts/predict.py --method ensemble --input assets/sample_input.json
```

Métodos disponíveis: `poisson`, `dixon_coles`, `elo` e `ensemble`.

## Modelo de ML

```bash
python scripts/train_ml.py --history assets/sample_history.csv --out model.pkl
python scripts/predict_ml.py --model model.pkl --features jogo.json
```

Veja `python scripts/train_ml.py --help` para as opções.

## Estrutura

- `scripts/predict.py`: modelos estatísticos e ensemble
- `scripts/train_ml.py` e `scripts/predict_ml.py`: treino e previsão com XGBoost
- `assets/`: exemplos de entrada e histórico de jogos
- `docs/`: notas sobre cada modelo, mercados e value betting

## Próximos passos

- Coletar dados reais de ligas por API
- Calibrar o peso do ensemble com backtest
- Criar uma interface web simples para consultar previsões
