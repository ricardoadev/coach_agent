import json
from google import genai
from prompts import ANALYSIS_PROMPT, RECENT_RUNS_ANALYSIS_PROMPT
import os
from dotenv import load_dotenv

# Carrega as variáveis do arquivo .env
load_dotenv()

# Cliente Gemini (chave em GEMINI_API_KEY)
_client = None


def _get_gemini_client():
    global _client
    if _client is None:
        api_key = os.getenv("GEMINI_API_KEY", "").strip()
        if not api_key:
            raise ValueError("GEMINI_API_KEY não configurada no .env")
        _client = genai.Client(api_key=api_key)
    return _client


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

    # IA (Gemini) entra AQUI
    explanation_result = generate_explanation(
        training_data,
        {
            "status": status,
            "alerts": alerts,
            "insights": insights
        }
    )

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

        client = _get_gemini_client()
        response = client.models.generate_content(
            model="gemini-3-flash-preview",
            contents=prompt,
        )

        explanation_text = response.text
        return explanation_text

    except Exception as e:
        error_message = str(e)
        error_type = type(e).__name__

        # Quota / rate limit (Gemini costuma incluir "429" ou "resource_exhausted")
        if "429" in error_message or "resource_exhausted" in error_message.lower() or "quota" in error_message.lower():
            print("Erro: Quota/cota Gemini esgotada. Verifique em https://aistudio.google.com/")
            return {
                "explanation": (
                    "Cota da API Gemini esgotada. "
                    "Verifique seu uso em https://aistudio.google.com/. "
                    "As análises técnicas acima continuam válidas."
                ),
                "error": {
                    "code": "quota_exceeded",
                    "message": error_message,
                    "type": "quota_exceeded",
                }
            }

        # API key inválida ou não fornecida
        if "api_key" in error_message.lower() or "401" in error_message or "403" in error_message:
            print(f"Erro da API Gemini (auth): {repr(e)}")
            return {
                "explanation": (
                    f"Erro de autenticação na API Gemini: {error_message}. "
                    "Verifique GEMINI_API_KEY no .env (https://aistudio.google.com/app/apikey). "
                    "As análises técnicas acima continuam válidas."
                ),
                "error": {
                    "code": "authentication_error",
                    "message": error_message,
                    "type": "api_error",
                }
            }

        # Outros erros
        print(f"Erro em generate_explanation (Gemini): {repr(e)}")
        import traceback
        traceback.print_exc()
        return {
            "explanation": (
                "Não foi possível gerar a explicação automática no momento. "
                "As análises técnicas acima continuam válidas."
            ),
            "error": {
                "code": "unknown",
                "message": error_message,
                "type": "general_error",
            }
        }


def _gemini_error_payload(error_message: str, code: str, err_type: str) -> dict:
    """Resposta padronizada quando a chamada Gemini falha (reutilizado em múltiplos prompts)."""
    return {
        "explanation": (
            "Não foi possível gerar a explicação automática no momento. "
            "Os dados dos treinos acima continuam válidos."
        ),
        "error": {
            "code": code,
            "message": error_message,
            "type": err_type,
        },
    }


def generate_explanation_recent_runs(training_rows: list[dict]):
    """Uma chamada Gemini com vários treinos normalizados."""
    try:
        rows_text = json.dumps(training_rows, ensure_ascii=False, indent=2)
        prompt = RECENT_RUNS_ANALYSIS_PROMPT.format(training_rows=rows_text)

        client = _get_gemini_client()
        response = client.models.generate_content(
            model="gemini-3-flash-preview",
            contents=prompt,
        )
        return response.text

    except Exception as e:
        error_message = str(e)
        if "429" in error_message or "resource_exhausted" in error_message.lower() or "quota" in error_message.lower():
            print("Erro: Quota/cota Gemini esgotada. Verifique em https://aistudio.google.com/")
            return {
                "explanation": (
                    "Cota da API Gemini esgotada. "
                    "Verifique seu uso em https://aistudio.google.com/."
                ),
                "error": {
                    "code": "quota_exceeded",
                    "message": error_message,
                    "type": "quota_exceeded",
                },
            }
        if "api_key" in error_message.lower() or "401" in error_message or "403" in error_message:
            print(f"Erro da API Gemini (auth): {repr(e)}")
            return {
                "explanation": (
                    f"Erro de autenticação na API Gemini: {error_message}. "
                    "Verifique GEMINI_API_KEY no .env."
                ),
                "error": {
                    "code": "authentication_error",
                    "message": error_message,
                    "type": "api_error",
                },
            }
        print(f"Erro em generate_explanation_recent_runs (Gemini): {repr(e)}")
        import traceback
        traceback.print_exc()
        return _gemini_error_payload(error_message, "unknown", "general_error")


def analyze_recent_runs(training_rows: list[dict]) -> dict:
    """
    Análise agregada de vários treinos (lista normalizada).
    Uma chamada Gemini com todos os dados.
    """
    if not training_rows:
        return {
            "status": "ok",
            "alerts": [],
            "insights": [],
            "summary": "Nenhuma corrida na lista.",
            "explanation": "Não há corridas na página solicitada para analisar.",
        }

    explanation_result = generate_explanation_recent_runs(training_rows)

    if isinstance(explanation_result, dict):
        explanation = explanation_result.get("explanation", "")
        api_error = explanation_result.get("error", None)
    else:
        explanation = explanation_result
        api_error = None

    result = {
        "status": "ok",
        "alerts": [],
        "insights": [],
        "summary": "Análise das corridas recentes.",
        "explanation": explanation,
    }
    if api_error:
        result["api_error"] = api_error
    return result
