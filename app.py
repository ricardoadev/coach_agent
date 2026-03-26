import time
from flask import Flask, request, jsonify

from agent import analyze_recent_runs, analyze_training
from normalize import normalize_strava_activities, strava_activity_to_training_data
from strava_client import get_activity, list_athlete_activities, StravaError

app = Flask(__name__)


def strava_error_response(e: StravaError) -> tuple[dict, int]:
    """Corpo JSON + status HTTP para erro Strava (único lugar)."""
    status = e.status_code if e.status_code else 502
    body = {
        "error": str(e),
        "code": "strava_error",
        "status_code": e.status_code,
    }
    if getattr(e, "response_body", None):
        body["strava_response"] = e.response_body
    return body, status


def parse_recent_runs_params(request) -> dict:
    """Merge JSON body (POST) e query string: per_page, page, before, after."""
    data = request.get_json(force=True, silent=True) or {}

    def get_int(key: str, default: int) -> int:
        raw = data.get(key)
        if raw is None or raw == "":
            raw = request.args.get(key, default)
        try:
            return int(raw)
        except (TypeError, ValueError):
            return default

    def get_optional_epoch(key: str):
        raw = data.get(key)
        if raw is not None and raw != "":
            try:
                return int(raw)
            except (TypeError, ValueError):
                return None
        return request.args.get(key, type=int)

    per_page = max(1, min(get_int("per_page", 30), 200))
    page = max(1, get_int("page", 1))
    return {
        "per_page": per_page,
        "page": page,
        "before": get_optional_epoch("before"),
        "after": get_optional_epoch("after"),
    }


def gemini_single_activity_response(training_data: dict) -> tuple[dict, int]:
    """analyze_training + montagem da resposta; retorna (body, http_status)."""
    try:
        t0 = time.perf_counter()
        result = analyze_training(training_data)
        elapsed = time.perf_counter() - t0
        print(f"[Log] Gemini: {elapsed:.2f}s", flush=True)
    except Exception as e:
        return ({
            "strava_ok": True,
            "training_data": training_data,
            "openai_error": {"message": str(e), "code": "gemini_exception"},
            "message": "Dados do Strava obtidos. Falha ao gerar análise com a IA (Gemini).",
        }, 503)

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
    return response_body, 200


def gemini_recent_runs_response(training_rows: list[dict]) -> tuple[dict, int]:
    """analyze_recent_runs + montagem da resposta; retorna (body, http_status)."""
    try:
        t0 = time.perf_counter()
        result = analyze_recent_runs(training_rows)
        elapsed = time.perf_counter() - t0
        print(f"[Log] Gemini (recent runs): {elapsed:.2f}s", flush=True)
    except Exception as e:
        return ({
            "strava_ok": True,
            "training_rows": training_rows,
            "openai_error": {"message": str(e), "code": "gemini_exception"},
            "message": "Dados do Strava obtidos. Falha ao gerar análise com a IA (Gemini).",
        }, 503)

    response_body = {
        "strava_ok": True,
        "count": len(training_rows),
        "training_rows": training_rows,
        "status": result["status"],
        "alerts": result["alerts"],
        "insights": result["insights"],
        "summary": result["summary"],
        "explanation": result["explanation"],
    }
    if result.get("api_error"):
        response_body["openai_error"] = result["api_error"]
        response_body["message"] = "Dados do Strava obtidos. Explicação da IA com falha (ver openai_error)."
    return response_body, 200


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

    try:
        t0_strava = time.perf_counter()
        activity = get_activity(activity_id)
        elapsed_strava = time.perf_counter() - t0_strava
        print(f"[Log] Strava: {elapsed_strava:.2f}s", flush=True)
    except StravaError as e:
        body, status = strava_error_response(e)
        return jsonify(body), status

    training_data = strava_activity_to_training_data(activity)
    body, status = gemini_single_activity_response(training_data)
    return jsonify(body), status


@app.route("/analyze/strava/recent-runs", methods=["POST"])
def analyze_strava_recent_runs():
    """
    Lista corridas recentes (Strava), normaliza e envia ao Gemini em uma chamada.
    Body JSON opcional ou query: per_page, page, before, after (epoch).
    """
    print("POST /analyze/strava/recent-runs", flush=True)
    params = parse_recent_runs_params(request)

    try:
        t0 = time.perf_counter()
        activities = list_athlete_activities(
            page=params["page"],
            per_page=params["per_page"],
            before=params["before"],
            after=params["after"],
            only_run=True,
        )
        elapsed = time.perf_counter() - t0
        print(f"[Log] Strava (lista corridas): {elapsed:.2f}s", flush=True)
    except StravaError as e:
        body, status = strava_error_response(e)
        return jsonify(body), status

    training_rows = normalize_strava_activities(activities)
    body, status = gemini_recent_runs_response(training_rows)
    return jsonify(body), status


@app.route("/strava/activities/recent-runs", methods=["GET"])
def strava_recent_runs():
    """
    Lista atividades recentes do atleta autenticado, apenas corrida (Run / VirtualRun).
    Query: per_page (1-200, default 30), page (default 1), optional before/after (epoch int).
    """
    params = parse_recent_runs_params(request)

    try:
        t0 = time.perf_counter()
        activities = list_athlete_activities(
            page=params["page"],
            per_page=params["per_page"],
            before=params["before"],
            after=params["after"],
            only_run=True,
        )
        elapsed = time.perf_counter() - t0
        print(f"[Log] Strava (lista corridas): {elapsed:.2f}s", flush=True)
    except StravaError as e:
        body, status = strava_error_response(e)
        return jsonify(body), status

    return jsonify({
        "count": len(activities),
        "activities": activities,
    })


if __name__ == "__main__":
    app.run(host="127.0.0.1", port=5001, debug=True)
