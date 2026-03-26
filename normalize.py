"""
Normalização: atividade Strava → training_data (contrato para o agente / OpenAI).
"""
# Mapeamento tipo Strava → training_type usado pelas regras do agente
STRAVA_TYPE_TO_TRAINING_TYPE = {
    "Run": "treino de tiro",
    "VirtualRun": "treino de tiro",
    "Ride": "ciclo",
}


def strava_activity_to_training_data(activity: dict) -> dict:
    """
    Converte o JSON de uma atividade Strava no dict training_data
    (contrato: prompts.TRAINING_DATA_OPTIONAL_KEYS + training_type, avg_hr, cadence).
    """
    strava_type = activity.get("type") or activity.get("sport_type", "")
    if isinstance(strava_type, dict):
        strava_type = strava_type.get("name", "")
    training_type = STRAVA_TYPE_TO_TRAINING_TYPE.get(strava_type, "rodagem leve")

    distance_m = activity.get("distance") or 0
    moving_time = activity.get("moving_time") or 0
    distance_km = round(distance_m / 1000, 2) if distance_m else 0
    pace_min_per_km = None
    if distance_km and distance_km > 0 and moving_time:
        pace_min_per_km = round((moving_time / 60) / distance_km, 1)

    avg_hr = activity.get("average_heartrate")
    if avg_hr is not None:
        avg_hr = round(float(avg_hr), 1)
    cadence = activity.get("average_cadence")
    if cadence is not None:
        cadence = float(cadence)
        # Strava retorna cadência por pé em Run; passos/min = cadência * 2
        if strava_type in ("Run", "VirtualRun"):
            cadence = cadence * 2
        cadence = round(cadence, 1)

    elevation = activity.get("total_elevation_gain")
    if elevation is not None:
        elevation = round(float(elevation), 1)

    out = {
        "training_type": training_type,
        "avg_hr": avg_hr,
        "cadence": cadence,
        "activity_name": activity.get("name"),
        "distance_km": distance_km if distance_km else None,
        "moving_time_seconds": moving_time if moving_time else None,
        "pace_min_per_km": pace_min_per_km,
        "elevation_gain_m": elevation,
        "start_date": activity.get("start_date"),
        "source": "strava",
        "strava_activity_id": activity.get("id"),
    }
    return out


def normalize_strava_activities(activities: list[dict]) -> list[dict]:
    """Normaliza uma lista de atividades Strava em training_data."""
    return [strava_activity_to_training_data(a) for a in activities]
