# Como executar o projeto localmente

## Pré-requisitos
- Python 3.x instalado
- Conta OpenAI com créditos disponíveis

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
Certifique-se de que o arquivo `.env` existe na raiz do projeto com:
```
OPENAI_API_KEY=sua_chave_aqui
```

### 4. Executar o servidor
```powershell
python app.py
```

O servidor estará disponível em: `http://127.0.0.1:5000`

## Testar no Postman/Insomnia:

**URL:** `http://127.0.0.1:5000/analyze`  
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
