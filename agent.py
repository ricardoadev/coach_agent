from openai import OpenAI
from openai import APIError
from prompts import ANALYSIS_PROMPT
import os
from dotenv import load_dotenv

# Carrega as variáveis do arquivo .env
load_dotenv()

client = OpenAI(api_key=os.getenv("OPENAI_API_KEY"))


def analyze_training(training_data):
    alerts = []
    insights = []

    training_type = training_data.get("training_type")
    avg_hr = training_data.get("avg_hr")
    cadence = training_data.get("cadence")

    # Regras
    if training_type == "rodagem leve" and avg_hr and avg_hr > 155:
        alerts.append("Frequência cardíaca elevada para uma rodagem leve.")

    if cadence and cadence < 165:
        insights.append("Cadência abaixo do ideal, possível perda de eficiência.")

    if alerts:
        status = "attention"
        summary = "Treino exige atenção."
    else:
        status = "ok"
        summary = "Treino dentro do esperado."

    # 🧠 IA entra AQUI
    explanation_result = generate_explanation(
        training_data,
        {
            "status": status,
            "alerts": alerts,
            "insights": insights
        }
    )
    
    # Se explanation_result é um dict, significa que teve erro
    if isinstance(explanation_result, dict):
        explanation = explanation_result.get("explanation", "")
        api_error = explanation_result.get("error", None)
    else:
        explanation = explanation_result
        api_error = None

    result = {
        "status": status,
        "alerts": alerts,
        "insights": insights,
        "summary": summary,
        "explanation": explanation
    }
    
    if api_error:
        result["api_error"] = api_error
    
    return result

def generate_explanation(training_data, rule_analysis):
    try:
        prompt = ANALYSIS_PROMPT.format(
            training_data=training_data,
            rule_analysis=rule_analysis
        )

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "user", "content": prompt}
            ]
        )

        # SDK da OpenAI retorna o texto assim:
        explanation_text = response.choices[0].message.content

        return explanation_text

    except APIError as e:
        # Tratamento específico para erros da API OpenAI
        error_code = getattr(e, 'code', None)
        error_message = str(e)
        
        if error_code == 'insufficient_quota':
            print("Erro: Quota da OpenAI esgotada. Verifique billing em https://platform.openai.com/account/billing")
            return {
                "explanation": (
                    "Quota da API OpenAI esgotada. "
                    "Por favor, verifique seu plano e adicione créditos em https://platform.openai.com/account/billing. "
                    "As análises técnicas acima continuam válidas."
                ),
                "error": {
                    "code": error_code,
                    "message": error_message,
                    "type": "insufficient_quota",
                    "billing_url": "https://platform.openai.com/account/billing"
                }
            }
        else:
            print(f"Erro da API OpenAI: {repr(e)}")
            return {
                "explanation": (
                    f"Erro na API OpenAI ({error_code or 'desconhecido'}): {error_message}. "
                    "As análises técnicas acima continuam válidas."
                ),
                "error": {
                    "code": error_code,
                    "message": error_message,
                    "type": "api_error"
                }
            }
    except Exception as e:
        # Log simples no terminal para depuração
        print("Erro em generate_explanation:", repr(e))
        import traceback
        traceback.print_exc()
        return {
            "explanation": (
                "Não foi possível gerar a explicação automática no momento. "
                "As análises técnicas acima continuam válidas."
            ),
            "error": {
                "code": "unknown",
                "message": str(e),
                "type": "general_error"
            }
        }
