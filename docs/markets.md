# Mercados além do 1X2

A partir das probabilidades de placar (matriz Poisson/Dixon-Coles), derive qualquer mercado por soma das células correspondentes.

## Over/Under gols

Para linha N.5 (ex: Over 2.5):

```
P(Over N.5) = soma de P(i,j) onde i + j > N
P(Under N.5) = 1 - P(Over N.5)
```

Linhas comuns: 0.5, 1.5, 2.5, 3.5, 4.5.

Para **linhas inteiras** (ex: Over 2.0, há push se total = 2): cálculo precisa separar exato:
```
P(Over 2)  = soma onde i+j > 2
P(Push 2)  = soma onde i+j = 2
P(Under 2) = soma onde i+j < 2
```

Para linhas asiáticas com fração (ex: Over 2.25 = metade em 2.0, metade em 2.5), calcule cada perna e some.

## BTTS (Both Teams To Score / Ambos Marcam)

```
P(BTTS Sim) = soma de P(i,j) onde i ≥ 1 E j ≥ 1
P(BTTS Não) = 1 - P(BTTS Sim)
```

Importante: BTTS é correlacionado com Over/Under. Em ligas com média alta de gols (Bundesliga, Eredivisie), BTTS Sim é mais provável.

## Dupla chance

```
P(1X) = P(casa) + P(empate)
P(X2) = P(empate) + P(fora)
P(12) = P(casa) + P(fora)
```

Mercado de margem menor — pague atenção redobrada à value, casas costumam ser eficientes aqui.

## Handicap asiático

Handicap +1 para o time A significa que A começa com 1 gol de vantagem. Para handicap -1.5 (casa precisa ganhar por 2+):

```
P(Casa -1.5) = soma de P(i,j) onde i - j ≥ 2
P(Fora +1.5) = 1 - P(Casa -1.5)
```

Para handicaps com fração (-0.25, -0.75 etc.), divida em duas pernas. Ex: -0.25 = metade em 0, metade em -0.5.

## Resultado e ambos marcam combinados

```
P(Casa vence E BTTS Sim) = soma de P(i,j) onde i > j E i ≥ 1 E j ≥ 1
```

Mercado popular, geralmente com odds altas mas margem da casa também alta.

## Escanteios

**Não use Poisson direto sobre escanteios sem cuidado**. Escanteios têm autocorrelação dentro de um jogo (time pressionando gera vários em sequência) e podem ser melhor modelados com binomial negativa.

Heurística aceitável:
1. Calcule média de escanteios por time (atacando + concedendo).
2. λ_corners_casa = (média_corners_casa × média_corners_concedidos_fora) / média_liga
3. Modelagem Poisson dá aproximação razoável para mercados Over/Under escanteios.

Linhas típicas: 8.5, 9.5, 10.5, 11.5 escanteios totais.

## Cartões

Mesma lógica de escanteios, mas com ajuste forte por:
- **Árbitro**: alguns árbitros dão muito mais cartões que outros. Se a info estiver disponível, ajuste λ_cards pelo histórico do árbitro.
- **Importância do jogo**: derbies, finais e jogos de rebaixamento geram mais cartões.
- **Rivalidade histórica**: H2H de cartões é mais preditivo que média geral.

Linhas típicas: 3.5, 4.5, 5.5 cartões totais.

## Primeiro a marcar / a marcar a qualquer momento

Para "Time A marca a qualquer momento":
```
P(A marca) = 1 - P(A não marca) = 1 - P_Poisson(0 gols | λ_A)
            = 1 - exp(-λ_A)
```

Para "Time A marca primeiro", precisa de modelagem temporal mais sofisticada (Poisson não-homogêneo ou modelo de processos competitivos). Aproximação grosseira:
```
P(A marca primeiro) ≈ λ_A / (λ_A + λ_B) × P(pelo menos 1 gol no jogo)
```

## Mercados de placar exato

Diretamente da matriz Poisson/Dixon-Coles:
```
P(placar X-Y) = P(i=X, j=Y)
```

Top 3 placares mais prováveis costumam somar 25-35% da probabilidade total. Casas pagam odds altas porque a probabilidade individual é baixa, mas a margem agregada do mercado de placar exato é das maiores.

## Margem de mercado e odds justas

A casa embute margem (overround). Para calcular margem implícita:

```
margem = (1/odd_casa + 1/odd_empate + 1/odd_fora) - 1
```

Margem típica:
- Mercados líquidos (Premier League 1X2): 2-4%
- Mercados menores: 5-10%
- Mercados exóticos (placar exato, scorers): 15-25%

Para extrair **probabilidade implícita justa** das odds:
```
prob_implicita_bruta_i = 1 / odd_i
prob_implicita_justa_i = prob_implicita_bruta_i / (1 + margem)
```

Ou seja, normalize as três probabilidades para somarem 1.

Para comparar com seu modelo (value betting), use a versão **justa**, não a bruta.
