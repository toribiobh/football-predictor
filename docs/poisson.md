# Modelo Poisson e Dixon-Coles

## Intuição

Gols em futebol seguem aproximadamente uma distribuição Poisson — eventos raros, independentes, com taxa média estável. Se um time marca em média 1.5 gols por jogo (λ = 1.5), a probabilidade de marcar k gols num jogo é:

$$P(X = k) = \frac{\lambda^k e^{-\lambda}}{k!}$$

A partir disso, dá pra calcular:
- Probabilidade de cada placar (matriz 2D combinando λ_casa e λ_fora)
- Probabilidade 1X2 (somando células da matriz: diagonal = empate, abaixo = casa, acima = fora)
- Over/Under (somando placares com total ≥ ou < linha)
- BTTS (somando placares onde ambos > 0)

## Cálculo de λ (gols esperados)

Versão simples (médias ajustadas pela liga):

```
λ_casa = (média_gols_marcados_casa) × (média_gols_sofridos_fora_adversário) / (média_geral_gols_casa_liga)
λ_fora = (média_gols_marcados_fora) × (média_gols_sofridos_casa_adversário) / (média_geral_gols_fora_liga)
```

Isso é o "ataque do time A vs defesa do time B, normalizado pelo nível da liga e pela vantagem de mando".

Versão mais robusta usa **força de ataque/defesa** estimada por mínimos quadrados ou máxima verossimilhança sobre toda a temporada. Ver `scripts/predict.py` para implementação.

## Limitações do Poisson puro

**Independência irrealista**: o modelo assume que gols de Casa e Fora são independentes. Na realidade, placares baixos (0-0, 1-0, 0-1, 1-1) são **mais frequentes** do que Poisson prevê, porque há correlação negativa (jogo travado, ambos cautelosos).

**Sem vantagem de mando explícita**: precisa ser embutida nos λs.

**Sem decaimento temporal**: jogos de 1 ano atrás pesam igual a jogos da semana passada.

## Dixon-Coles: ajuste para placares baixos

Dixon-Coles (1997) corrige a independência aplicando um fator τ aos placares 0-0, 1-0, 0-1, 1-1:

```
P_ajustado(i,j) = P_poisson(i,j) × τ(i, j, λ_casa, λ_fora, ρ)
```

Onde ρ é o parâmetro de correlação (tipicamente -0.1 a -0.2 em ligas reais). Quando ρ < 0, placares baixos ganham probabilidade.

A função τ:
- τ(0,0) = 1 - λ_casa × λ_fora × ρ
- τ(0,1) = 1 + λ_casa × ρ
- τ(1,0) = 1 + λ_fora × ρ
- τ(1,1) = 1 - ρ
- τ(i,j) = 1 para outros casos

## Decaimento temporal

Dixon-Coles também propõe ponderar jogos por idade:

```
peso(t) = exp(-ξ × t)
```

Onde t é a idade do jogo em dias (ou meio-tempos de temporada) e ξ é a taxa de decaimento (típico: 0.005 a 0.02 por dia).

Implicação: jogo de 100 dias atrás com ξ=0.01 pesa ~37% de um jogo de hoje.

## Quando usar

- **Poisson simples**: protótipo rápido, amostra pequena (<30 jogos por time), pedido casual.
- **Dixon-Coles**: produção, amostra ≥ 50 jogos por time, quando precisar de probabilidade calibrada para placar exato e mercados de poucos gols.

## Validação

Sempre que possível, valide num conjunto de teste:
- **Log-loss**: penaliza previsões confiantes erradas. Quanto menor, melhor.
- **Brier score**: erro quadrático médio das probabilidades.
- **Ranked Probability Score (RPS)**: específico para mercados ordinais como 1X2.

RPS de 0.20 ou menos é considerado bom em previsão de futebol.
