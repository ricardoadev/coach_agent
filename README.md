# Coach Agent

Agente de IA para análise pós-treino de corrida.

## Objetivo
- Receber dados de um treino
- Gerar feedback técnico estilo treinador

## Tecnologias
- Python 3.x
- Flask (API REST)
- Google Gemini API (gemini-2.0-flash)
- Pytest (Testes automatizados)

## Instalação

1. Clone o repositório:
```bash
git clone https://github.com/ricardoadev/coach_agent.git
cd coach_agent
```

2. Crie e ative o ambiente virtual:
```bash
python -m venv .venv
.venv\Scripts\activate  # Windows
# ou
source .venv/bin/activate  # Linux/Mac
```

3. Instale as dependências:
```bash
pip install -r requirements.txt
```

4. Configure as variáveis de ambiente:
Copie `.env.example` para `.env` e preencha:
```
GEMINI_API_KEY=sua_chave_gemini

# Strava (v1)
STRAVA_CLIENT_ID=seu_client_id
STRAVA_CLIENT_SECRET=seu_client_secret
STRAVA_REFRESH_TOKEN=seu_refresh_token
```
Chave Gemini: [Google AI Studio](https://aistudio.google.com/app/apikey). Strava: [Strava API Settings](https://www.strava.com/settings/api).

## Uso

Execute o servidor:
```bash
python app.py
```

A API estará disponível em `http://127.0.0.1:5001`

### Endpoint: POST /analyze

Exemplo de requisição:
```json
{
  "training_type": "rodagem leve",
  "avg_hr": 160,
  "cadence": 160
}
```

Exemplo de resposta:
```json
{
  "status": "attention",
  "alerts": ["Frequência cardíaca elevada para uma rodagem leve."],
  "insights": ["Cadência abaixo do ideal, possível perda de eficiência."],
  "summary": "Treino exige atenção.",
  "explanation": "Análise gerada pela IA..."
}
```

### POST /analyze/strava/recent-runs

Lista corridas recentes (Strava), normaliza e envia **uma única** requisição ao Gemini com todos os treinos da página. Body JSON ou query: `per_page` (1–200), `page`, opcional `before` / `after` (epoch). A resposta inclui `strava_ok`, `count`, `training_rows` (normalizados) e os campos de análise (`status`, `summary`, `explanation`, etc.). Em falha da IA, `strava_ok` pode continuar `true` com `openai_error` (mesmo padrão do `/analyze/strava`).

### GET /strava/activities/recent-runs

Lista atividades recentes do atleta (Strava `GET /athlete/activities`), **filtradas a corrida** (`Run` / `VirtualRun`), **sem** chamar a IA. Query opcional: `per_page` (1–200), `page`, `before`, `after` (epoch). Ver `SETUP_LOCAL.md` para exemplos.

## Testes

Execute os testes automatizados:
```bash
# Todos os testes
pytest

# Com cobertura de código
pytest --cov=agent --cov=app --cov-report=html

# Testes específicos
pytest tests/test_agent.py
pytest tests/test_app.py

# Modo verboso
pytest -v
```

Os testes incluem:
- Testes unitários das funções de análise
- Testes de integração da API Flask
- Testes de tratamento de erros
- Mock da API OpenAI para testes sem custo
