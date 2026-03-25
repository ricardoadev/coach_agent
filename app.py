import time
from flask import Flask, request, jsonify

from agent import analyze_training
from normalize import strava_activity_to_training_data
from strava_client import get_activity, list_athlete_activities, StravaError

app = Flask(__name__)


@app.route("/analyze", methods=["POST"])
def analyze():
    """
    Exemplo de corpo esperado (JSON):
    {
        "training_type": "rodagem leve",
        "avg_hr": 160,
        "cadence": 160
    }
    """
    data = request.get_json(force=True, silent=True) or {}
    t0 = time.perf_counter()
    result = analyze_training(data)
    elapsed = time.perf_counter() - t0
    print(f"[Log] Gemini: {elapsed:.2f}s", flush=True)
    return jsonify(result)


@app.route("/analyze/strava", methods=["POST"])
def analyze_strava():
    """
    Analisa uma atividade Strava pelo ID.
    Body (JSON): { "activity_id": 1234567890 }
    """
    print("POST /analyze/strava recebido", flush=True)
    data = request.get_json(force=True, silent=True) or {}
    activity_id = data.get("activity_id")
    if activity_id is None:
        return jsonify({
            "error": "activity_id is required",
            "code": "missing_activity_id",
        }), 400
    try:
        activity_id = int(activity_id)
    except (TypeError, ValueError):
        return jsonify({
            "error": "activity_id must be an integer",
            "code": "invalid_activity_id",
        }), 400
    # 1) Strava: buscar atividade e normalizar (isolado)
    try:
        t0_strava = time.perf_counter()
        activity = get_activity(activity_id)
        elapsed_strava = time.perf_counter() - t0_strava
        print(f"[Log] Strava: {elapsed_strava:.2f}s", flush=True)
    except StravaError as e:
        status = e.status_code if e.status_code else 502
        body = {
            "error": str(e),
            "code": "strava_error",
            "status_code": e.status_code,
        }
        if getattr(e, "response_body", None):
            body["strava_response"] = e.response_body
        return jsonify(body), status

    training_data = strava_activity_to_training_data(activity)

    # 2) Gemini: análise e explicação (isolado; falha não apaga sucesso do Strava)
    try:
        t0_gemini = time.perf_counter()
        result = analyze_training(training_data)
        elapsed_gemini = time.perf_counter() - t0_gemini
        print(f"[Log] Gemini: {elapsed_gemini:.2f}s", flush=True)
    except Exception as e:
        return jsonify({
            "strava_ok": True,
            "training_data": training_data,
            "openai_error": {"message": str(e), "code": "gemini_exception"},
            "message": "Dados do Strava obtidos. Falha ao gerar análise com a IA (Gemini).",
        }), 503

    response_body = {
        "strava_ok": True,
        "status": result["status"],
        "alerts": result["alerts"],
        "insights": result["insights"],
        "summary": result["summary"],
        "explanation": result["explanation"],
    }
    if result.get("api_error"):
        response_body["openai_error"] = result["api_error"]
        response_body["message"] = "Dados do Strava obtidos. Explicação da IA com falha (ver openai_error)."
    return jsonify(response_body)


@app.route("/strava/activities/recent-runs", methods=["GET"])
def strava_recent_runs():
    """
    Lista atividades recentes do atleta autenticado, apenas corrida (Run / VirtualRun).
    Query: per_page (1-200, default 30), page (default 1), optional before/after (epoch int).
    """
    try:
        per_page = int(request.args.get("per_page", 30))
    except (TypeError, ValueError):
        per_page = 30
    try:
        page = int(request.args.get("page", 1))
    except (TypeError, ValueError):
        page = 1
    before = request.args.get("before", type=int)
    after = request.args.get("after", type=int)

    try:
        t0 = time.perf_counter()
        activities = list_athlete_activities(
            page=page,
            per_page=per_page,
            before=before,
            after=after,
            only_run=True,
        )
        elapsed = time.perf_counter() - t0
        print(f"[Log] Strava (lista corridas): {elapsed:.2f}s", flush=True)
    except StravaError as e:
        status = e.status_code if e.status_code else 502
        body = {
            "error": str(e),
            "code": "strava_error",
            "status_code": e.status_code,
        }
        if getattr(e, "response_body", None):
            body["strava_response"] = e.response_body
        return jsonify(body), status

    return jsonify({
        "count": len(activities),
        "activities": activities,
    })


if __name__ == "__main__":
    # host="0.0.0.0" para aceitar conexões externas se necessário
    app.run(host="127.0.0.1", port=5001, debug=True)

