# Guia para agentes (Cursor / IA)

Use este arquivo como contexto do projeto em novos chats. Não invente endpoints ou variáveis.

## Projeto

- **API Flask**, single user, POC de aprendizado.
- **Strava** + **Gemini** (Google AI): análise com IA (uma atividade ou várias corridas recentes).

## Fluxo

1. **app.py** — Rotas:
   - `POST /analyze`: body JSON manual → `analyze_training` (Gemini).
   - `POST /analyze/strava`: body `{"activity_id": <id>}` → Strava → normalização → Gemini.
   - `POST /analyze/strava/recent-runs`: lista corridas (Strava) → `normalize_strava_activities` → `analyze_recent_runs` (uma chamada Gemini com todos os treinos). Body JSON ou query: `per_page`, `page`, opcional `before`/`after` (epoch).
   - `GET /strava/activities/recent-runs`: só lista atividades (sem IA), filtradas a **Run** / **VirtualRun** (mesmos parâmetros de paginação).
2. **Strava**: token (refresh em `.strava_refresh` ou `STRAVA_REFRESH_TOKEN` no .env) + `get_activity(id)` e `list_athlete_activities(..., only_run=True)` em `strava_client.py` (endpoint `GET /athlete/activities`).
3. **normalize.py** — `strava_activity_to_training_data` e `normalize_strava_activities`: Strava → contrato training_data (cadência Run × 2).
4. **agent.py** — Regras (FC, cadência) + `generate_explanation` (Gemini) para um treino; `analyze_recent_runs` + `generate_explanation_recent_runs` para vários. Retorno: status, alerts, insights, summary, explanation.

## Regras

- **Não inventar** endpoints ou variáveis de ambiente. Seguir **.env.example** e **README.md**.
- Testes: pytest; mockar Strava e Gemini quando necessário.
- Porta do servidor: **5001** (evitar conflito com 5000).