# Como executar o projeto localmente

## Pré-requisitos
- Python 3.x instalado
- Chave da API Gemini (Google AI Studio; plano gratuito disponível)

## Passos para executar:

### 1. Ativar o ambiente virtual
```powershell
# Windows PowerShell
.venv\Scripts\Activate.ps1

# Se der erro de política de execução, execute antes:
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

### 2. Instalar dependências (se necessário)
```powershell
pip install -r requirements.txt
```

### 3. Configurar variáveis de ambiente
Copie o arquivo de exemplo e preencha os valores:
```powershell
copy .env.example .env
```

Certifique-se de que o `.env` contém:

**Gemini (Google AI)**
- `GEMINI_API_KEY` — sua chave da API Gemini. Obtenha em [Google AI Studio](https://aistudio.google.com/app/apikey). Se aparecer erro de autenticação ou 401/403, confira se a variável está no `.env` e com a chave válida.

**Strava (v1)**  
Obtenha em [Strava API Settings](https://www.strava.com/settings/api). Após o fluxo OAuth (uma vez), guarde o `refresh_token` no `.env`.
- `STRAVA_CLIENT_ID` — ID do aplicativo
- `STRAVA_CLIENT_SECRET` — segredo do aplicativo
- `STRAVA_REFRESH_TOKEN` — token de refresh (renova o access token). O app grava o novo refresh token em `.strava_refresh` após cada renovação (arquivo gitignored).

**Se der `strava_error` 400 ao chamar `/analyze/strava`:**
- O Strava devolve 400 no refresh quando: `client_id`, `client_secret` ou `refresh_token` estão errados, ou o refresh token já foi usado (ele é de uso único; após cada renovação usamos o novo salvo em `.strava_refresh`).
- Confira no `.env`: sem aspas a mais, sem espaços no início/fim. Valores iguais aos do [Strava API](https://www.strava.com/settings/api).
- Se já rodou o app antes: apague o arquivo `.strava_refresh` na raiz do projeto e coloque no `.env` um **refresh token novo** (obtido de novo pelo fluxo OAuth). Depois rode o POST de novo.
- A resposta do erro agora inclui `strava_response` com o corpo que o Strava devolveu (ajuda a ver o motivo exato).
- **Para debugar:** no `.env` adicione `STRAVA_DEBUG=1`, reinicie o servidor e faça o POST de novo. No **terminal** onde o app está rodando aparecerá de onde o token foi lido (arquivo ou .env), o tamanho e o início/fim do token (para conferir se é o mesmo que você colocou). Assim você vê se o app está usando outro token ou se há espaço/quebra no valor.

### 4. Executar o servidor

**Lembrete:** o ambiente virtual precisa estar ativo, senão dá `ModuleNotFoundError` (openai, flask, etc.).

Na pasta do projeto, use **uma** das opções:

**Opção A — um comando só (ativa o venv e sobe o app):**
```powershell
cd "c:\IA\coah_agent"; .\.venv\Scripts\Activate.ps1; python app.py
```

**Opção B — script na raiz do projeto:**
```powershell
.\run.ps1
```

**Opção C — manual (ativar venv, depois rodar):**
```powershell
.\.venv\Scripts\Activate.ps1
python app.py
```

O servidor estará disponível em: `http://127.0.0.1:5001`

## Testar no Postman/Insomnia:

**URL:** `http://127.0.0.1:5001/analyze`  
**Método:** `POST`  
**Headers:**
```
Content-Type: application/json
```

**Body (JSON):**
```json
{
  "training_type": "rodagem leve",
  "avg_hr": 160,
  "cadence": 160
}
```

## Resposta esperada:
```json
{
  "status": "attention",
  "alerts": ["Frequência cardíaca elevada para uma rodagem leve."],
  "insights": ["Cadência abaixo do ideal, possível perda de eficiência."],
  "summary": "Treino exige atenção.",
  "explanation": "Análise gerada pela IA..."
}
```

---

### Endpoint Strava (v1): POST /analyze/strava

**URL:** `http://127.0.0.1:5001/analyze/strava`  
**Método:** `POST`  
**Headers:** `Content-Type: application/json`

**Body (JSON):**
```json
{
  "activity_id": 1234567890
}
```
Substitua `1234567890` pelo ID da atividade no Strava (ex.: da URL `strava.com/activities/1234567890`).

A resposta tem o mesmo formato do `/analyze` (status, alerts, insights, summary, explanation).

---

### Lista recentes: corridas (GET /strava/activities/recent-runs)

**URL:** `http://127.0.0.1:5001/strava/activities/recent-runs`  
**Método:** `GET`

**Query (opcional):**
- `per_page` — quantidade máxima de atividades a pedir ao Strava por página (1–200, default 30)
- `page` — página (default 1)
- `before` / `after` — timestamps Unix opcionais (filtro de data na API Strava)

A resposta contém só atividades de **corrida** (`Run` ou `VirtualRun`), dentro da página solicitada:

```json
{
  "count": 2,
  "activities": [ { "id": ..., "name": "...", "sport_type": "Run", ... }, ... ]
}
```

**Exemplo:** `http://127.0.0.1:5001/strava/activities/recent-runs?per_page=20&page=1`

---

### Análise com IA: POST /analyze/strava/recent-runs

Mesmos parâmetros de paginação que o GET acima (`per_page`, `page`, `before`, `after`), no **body JSON** ou na **query string**. O servidor busca as corridas no Strava, normaliza e chama o Gemini **uma vez** com a lista de treinos.

**URL:** `http://127.0.0.1:5001/analyze/strava/recent-runs`  
**Método:** `POST`  
**Headers:** `Content-Type: application/json` (body opcional)

**Body (JSON) exemplo:**
```json
{
  "per_page": 15,
  "page": 1
}
```

**Resposta (campos principais):** `strava_ok`, `count`, `training_rows`, `status`, `summary`, `explanation`; em problema só da IA, pode vir `openai_error`.
