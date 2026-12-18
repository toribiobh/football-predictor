# Value betting e gestão de banca

## Conceito de edge

Uma aposta tem **valor positivo (value/edge)** quando a probabilidade real do evento é maior que a probabilidade implícita na odd oferecida pela casa.

```
edge = (P_modelo × odd_decimal) - 1
```

Se edge > 0, em teoria a aposta é lucrativa no longo prazo. Edge de 0.05 significa 5% de retorno esperado por unidade apostada.

### Exemplo

- Modelo diz: P(Casa vence) = 50%
- Casa oferece: odd 2.20 para Casa
- Probabilidade implícita bruta: 1/2.20 = 0.4545 (45.45%)
- Edge: 0.50 × 2.20 − 1 = **+0.10** (10% de edge)

## Ceticismo obrigatório

**Edges muito altos quase sempre indicam erro seu, não erro da casa.**

Casas operam com modelos sofisticados, ajustam odds em tempo real conforme volume apostado, e empregam traders profissionais. Linhas pré-jogo em mercados líquidos (1X2 de ligas top) são tipicamente eficientes.

Distribuição típica de edges reais em apostadores profissionais bem-sucedidos:
- 60-65% das apostas: edge entre 0% e 5%
- 25% das apostas: edge entre 5% e 10%
- 10% das apostas: edge > 10%

Se seu modelo está cuspindo edges de 20-30% rotineiramente, **investigue antes de apostar**:
1. Dados de entrada têm erro?
2. Modelo está vendo padrão espúrio (overfitting)?
3. Casa precificou contra info que você não tem (desfalque, escândalo, mudança de técnico)?
4. Mercado é exótico/menos líquido?

## Ajuste por incerteza do modelo

Mesmo com edge calculado, aplique fator de desconto pela incerteza do próprio modelo. Heurística conservadora:

```
edge_ajustado = edge_calculado × confianca_modelo
```

Onde confiança_modelo é 0.5 a 1.0, baseado em:
- Tamanho da amostra (>500 jogos: 0.9; <50 jogos: 0.5)
- Qualidade dos dados (com xG e desfalques: 0.95; só placares: 0.75)
- Calibração validada (sim: 0.95; não verificada: 0.7)

Aposte apenas se `edge_ajustado > 2%` (limite mínimo recomendado).

## Kelly Criterion para stake

Kelly Criterion dá o tamanho ótimo da aposta para maximizar crescimento logarítmico da banca:

```
stake_kelly = (P_modelo × (odd - 1) - (1 - P_modelo)) / (odd - 1)
            = edge / (odd - 1)
```

### Exemplo
- P = 0.50, odd = 2.20
- Edge = 0.10
- stake_kelly = 0.10 / 1.20 = **8.33%** da banca

### Kelly fracionário (recomendado)

Full Kelly é matematicamente ótimo mas volátil. Profissionais usam **Kelly fracionário** (1/4 a 1/2 do Kelly cheio):

```
stake_real = stake_kelly × fator
```

Onde fator = 0.25 (Kelly quarto) ou 0.5 (meio Kelly). Reduz variância dramaticamente em troca de crescimento ligeiramente menor.

No exemplo acima, Kelly quarto = 8.33% × 0.25 = **2.08% da banca**.

### Quando NÃO usar Kelly

- Edge calculado é frágil/baixa confiança → reduza para flat betting (% fixo, ex 1% da banca).
- Múltiplas apostas correlacionadas no mesmo dia → ajustar para evitar exposição agregada >10%.
- Banca pequena onde apostas ficariam impraticáveis (apostar R$0.40) → use stake fixo mínimo.

## Gestão de banca: regras básicas

1. **Bankroll separado**: apostas saem de banca dedicada, não do dinheiro do mês.
2. **Stake máximo por aposta**: 5% da banca, mesmo com Kelly recomendando mais. Choques acontecem.
3. **Drawdown plan**: se banca cair 30%, **reduza stakes pela metade** até recuperar. Se cair 50%, pare e reavalie modelo.
4. **Registro de todas as apostas**: data, mercado, odd, stake, P do modelo, edge calculado, resultado. Essencial para auditar performance real do modelo.
5. **ROI honesto**: meça em centenas de apostas, não em dezenas. Variância é grande.

## Sinalizando value bets na resposta

Quando o usuário fornecer odds e o modelo identificar value, apresente assim:

```
### Value bets identificadas

| Mercado | Odd casa | Prob modelo | Edge | Confiança | Stake sugerida |
|---|---|---|---|---|---|
| Casa vence | 2.20 | 50.0% | +10.0% | Média | 2.0% banca |
| Over 2.5 | 1.85 | 58.0% | +7.3% | Alta | 1.8% banca |

Stakes calculadas via Kelly quarto sobre edge ajustado.
Banca de referência: R$ 1.000 → R$ 20 / R$ 18.
```

**Sempre** inclua o disclaimer:

> Apostas envolvem risco financeiro. Edge teórico não garante lucro — variância é grande no curto prazo, e a calibração do modelo precisa ser validada em produção. Considere também aspectos regulatórios e de saúde financeira/comportamental.

## Quando recusar recomendação

- Usuário pede recomendação sem fornecer odds → explique que value depende de odds, peça as odds ou recuse com clareza.
- Edge calculado < 2% após ajuste → não recomende, mostre que está abaixo do threshold.
- Usuário mostra sinais de aposta problemática (perseguir perdas, apostas desproporcionais, fala de dependência) → não recomende stake nenhum, sugira buscar apoio. No Brasil: Jogadores Anônimos, CVV 188.
