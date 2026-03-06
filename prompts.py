# Contrato do payload enviado à IA (Gemini) (training_data):
# Obrigatórios para regras: training_type, avg_hr, cadence
# Opcionais (enriquecem o prompt; a IA não deve inventar):
TRAINING_DATA_OPTIONAL_KEYS = (
    "activity_name",
    "distance_km",
    "moving_time_seconds",
    "pace_min_per_km",
    "elevation_gain_m",
    "start_date",
    "source",
    "strava_activity_id",
)

ANALYSIS_PROMPT = """
Você é um treinador de corrida experiente.

Abaixo estão os dados de um treino e a análise técnica feita por regras.

Dados do treino:
{training_data}

Análise por regras:
{rule_analysis}

Explique o treino de forma clara e objetiva para o atleta e sugira
uma ação simples para o próximo treino.

Não contradiga as regras.
Não invente dados.
Seja direto e profissional.
"""