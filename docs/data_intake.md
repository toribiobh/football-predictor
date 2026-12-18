# Ingestão de dados

A skill aceita quatro formatos. Identifique o que o usuário forneceu e siga o procedimento correspondente.

## Formato 1: Nomes de times + liga

Quando o usuário só diz "Flamengo vs Palmeiras, Brasileirão", os dados precisam ser coletados.

**Opções, em ordem de preferência:**

1. **Pedir ao usuário** os últimos 5-10 jogos de cada time (gols feitos/sofridos como mandante e visitante). Maior controle, menor risco de dado errado.
2. **Buscar via web_search** sites públicos confiáveis (transfermarkt, sofascore, fbref, flashscore). Use apenas para dados objetivos (placares, datas). Evite "previsões" de outros sites — viesa o modelo.
3. **API esportiva** (API-Football, Sportmonks, football-data.org). Requer chave do usuário.

**Mínimo aceitável**: 5 jogos recentes por time, separados em casa/fora se possível. Abaixo disso, declare a previsão como "indicativa, baixa confiança".

## Formato 2: Planilha (CSV/XLSX)

Schema esperado (colunas obrigatórias em **negrito**):

| Coluna | Tipo | Obrigatória | Descrição |
|---|---|---|---|
| **date** | YYYY-MM-DD | sim | Data do jogo |
| **home_team** | string | sim | Time mandante |
| **away_team** | string | sim | Time visitante |
| **home_goals** | int | sim | Gols do mandante |
| **away_goals** | int | sim | Gols do visitante |
| league | string | não | Liga/competição |
| home_xg | float | não | Expected goals casa |
| away_xg | float | não | Expected goals fora |
| home_corners | int | não | Escanteios casa |
| away_corners | int | não | Escanteios fora |
| home_cards | int | não | Cartões casa |
| away_cards | int | não | Cartões fora |

**Validação obrigatória** antes de calcular:
- Datas em ordem cronológica ou ordenáveis
- Sem placares negativos ou ausentes
- Nomes de times consistentes (cuidado com "Flamengo" vs "Flamengo-RJ")
- Sem duplicatas (mesma data, mesmos times)

Reporte ao usuário linhas descartadas e o motivo.

## Formato 3: URL/API

**Para URL pública**: use `web_fetch`. Para HTML de sites como fbref ou sofascore, extraia tabelas com pandas (`pd.read_html`). Para JSON de API, use `requests` direto.

**Para API autenticada**: peça a chave ao usuário e nunca a registre em logs ou arquivos versionados. Use variável de ambiente:

```bash
export API_FOOTBALL_KEY="<chave>"
```

APIs comuns e endpoints úteis:
- API-Football: `/fixtures?team={id}&last=10`
- football-data.org: `/teams/{id}/matches?status=FINISHED&limit=10`

## Formato 4: Misto

Combine fontes mas registre proveniência. Exemplo:

```json
{
  "home_team": {"name": "Flamengo", "data_source": "user_provided"},
  "away_team": {"name": "Palmeiras", "data_source": "fbref.com/.../palmeiras"},
  "head_to_head": {"data_source": "transfermarkt"}
}
```

Se o usuário pedir auditoria depois, é importante saber o que veio de onde.

## Recência e janela temporal

- **Forma recente**: últimos 5-10 jogos. Peso maior na previsão.
- **Temporada atual**: todos os jogos da temporada em curso. Base para xG e médias de gols.
- **Histórico longo**: 2-3 temporadas. Útil para Elo e para H2H.

Jogos com mais de 18 meses devem ter peso reduzido — composição do elenco muda muito.

## Sinalizando dado faltante

Se a previsão sai com dado parcial, declare na seção "Confiança e limitações" da resposta final:

> "Análise baseada em 6 jogos do mandante e 4 do visitante. Não há dados de xG nem de desfalques. Previsão considerada de **confiança média-baixa**."
