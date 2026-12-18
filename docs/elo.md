# Sistema Elo para futebol

## Intuição

Elo é um rating dinâmico: cada time tem uma pontuação, e a probabilidade de vencer depende da diferença de rating com o adversário. Após cada jogo, o rating é atualizado conforme o resultado real vs o esperado.

Originário do xadrez, foi adaptado para futebol (FIFA usa uma variante; clubelo.com mantém Elo de clubes europeus).

## Probabilidade esperada

Diferença de rating D = R_casa - R_fora + H, onde H é o ajuste por mando (típico: 60 a 100 pontos).

Probabilidade do mandante:

$$P_{casa} = \frac{1}{1 + 10^{-D/400}}$$

Exemplos com H=70:
- Mesmo rating, mando neutro: P_casa = 0.50
- Mesmo rating, mando do A: P_casa ≈ 0.60
- A com 100 pontos a mais, em casa: P_casa ≈ 0.73

## Atualização após o jogo

```
R_novo = R_velho + K × (resultado_real - resultado_esperado)
```

Onde:
- resultado_real: 1 (vitória), 0.5 (empate), 0 (derrota)
- K: fator de aprendizado, tipicamente 20-30 para clubes, 30-60 para seleções

**Ajuste por margem de gols** (variante usada por clubelo):

```
K_efetivo = K × G_factor
```

Onde G_factor cresce com a diferença de gols:
- diferença 1: G = 1
- diferença 2: G = 1.5
- diferença 3+: G = (11 + diff) / 8

Isso penaliza/recompensa mais goleadas do que vitórias apertadas.

## Convertendo Elo em 1X2

Elo dá P(casa vence). Para extrair empate e P(fora vence) separadamente, há duas abordagens:

1. **Calibração empírica**: ajustar uma função que mapeia diferença de Elo em distribuição 1X2 com base no histórico da liga. Ex: para D=0 (jogo equilibrado), distribuição típica é ~38/28/34.

2. **Combinar com Poisson**: usar Elo para calibrar os λs de Poisson:
   ```
   λ_casa = λ_base × (1 + α × D/400)
   λ_fora = λ_base × (1 - α × D/400)
   ```
   E rodar Poisson normal a partir dos λs ajustados.

A abordagem 2 é melhor porque mantém consistência com previsão de placar.

## Quando usar Elo

- **Comparações entre ligas**: Elo absorve diferença de força. Útil em Libertadores, Champions, mata-matas internacionais.
- **Times com pouco histórico recente entre si**: Elo agrega força global, não só H2H.
- **Como reality-check do Poisson**: se Poisson diz que time X é favorito mas Elo discorda, investigar.

## Limitações

- Elo é **força média**; não captura forma recente fina nem desfalques.
- Atualização é reativa, não preditiva — ratings ajustam após o jogo, não antecipam mudanças.
- Para times com pouquíssimos jogos no sistema, ratings iniciais são chutes (geralmente 1500).

## Inicialização e calibração

Para construir Elo do zero numa liga:
1. Atribua 1500 a todos os times no início.
2. Rode todos os jogos históricos em ordem cronológica.
3. Após 1-2 temporadas, ratings convergem para níveis realistas (típico: 1300 para zebra, 1800 para grandes europeus).
4. Verifique calibração: vitórias de mandantes em jogos "equilibrados" (D≈0) devem ficar perto de 45% (ligas europeias) ou 50% (Brasileirão, América do Sul, onde mando pesa mais).

## H (vantagem de mando) por liga

Calibre H empiricamente por liga, porque varia muito:
- Premier League: ~65
- Bundesliga: ~70
- Brasileirão Série A: ~85-100 (mando pesa mais)
- Champions League: ~80

Para calcular: H = média(R_casa - R_fora) que zera o viés de previsão no histórico.
