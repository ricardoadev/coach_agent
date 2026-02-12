# Coach Agent

Agente de IA para análise pós-treino de corrida.

## Objetivo
- Receber dados de um treino
- Gerar feedback técnico estilo treinador

## Tecnologias
- Python 3.x
- Flask (API REST)
- OpenAI API (GPT-4o-mini)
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
Crie um arquivo `.env` na raiz do projeto:
```
OPENAI_API_KEY=sua_chave_aqui
```

## Uso

Execute o servidor:
```bash
python app.py
```

A API estará disponível em `http://127.0.0.1:5000`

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
