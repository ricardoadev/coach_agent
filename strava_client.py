"""
Cliente Strava (v1): token, uma atividade, e lista de atividades do atleta.
Refresh do access token via client_id + client_secret + refresh_token.
"""
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

load_dotenv()

STRAVA_OAUTH_URL = "https://www.strava.com/oauth/token"
STRAVA_API_BASE = "https://www.strava.com/api/v3"
REFRESH_TOKEN_FILE = Path(__file__).resolve().parent / ".strava_refresh"


class StravaError(Exception):
    """Erro ao chamar a API Strava."""
    def __init__(self, message: str, status_code: int | None = None, response_body: str | None = None):
        self.status_code = status_code
        self.response_body = response_body
        super().__init__(message)


def _debug(msg: str) -> None:
    """Log no console quando STRAVA_DEBUG=1 no .env (ajuda a debugar token)."""
    if os.getenv("STRAVA_DEBUG", "").strip().lower() in ("1", "true", "yes"):
        print(f"[Strava debug] {msg}", flush=True)


def _get_refresh_token() -> str:
    """Lê o refresh token: primeiro do arquivo .strava_refresh, senão do env."""
    if REFRESH_TOKEN_FILE.exists():
        token = REFRESH_TOKEN_FILE.read_text(encoding="utf-8").strip()
        _debug(f"refresh_token lido do ARQUIVO: {REFRESH_TOKEN_FILE}")
        _debug(f"  tamanho={len(token)}, início={token[:8]}... fim={token[-4:]}")
        _debug(f"  repr (espaços/quebras): {repr(token)[:50]}...")
        return token
    token = os.getenv("STRAVA_REFRESH_TOKEN", "").strip()
    _debug(f"refresh_token lido do .ENV (arquivo .strava_refresh não existe)")
    _debug(f"  tamanho={len(token)}, início={token[:8] if token else ''}... fim={token[-4:] if token else ''}")
    if token:
        _debug(f"  repr (espaços/quebras): {repr(token)[:50]}...")
    if not token:
        raise StravaError(
            "STRAVA_REFRESH_TOKEN não configurado. "
            "Defina no .env ou execute o fluxo OAuth e salve o refresh_token."
        )
    return token


def _save_refresh_token(token: str) -> None:
    """Persiste o novo refresh token (Strava retorna um novo a cada refresh)."""
    REFRESH_TOKEN_FILE.write_text(token, encoding="utf-8")


def refresh_access_token() -> str:
    """
    Obtém um access token válido: POST em oauth/token com refresh_token.
    Atualiza o arquivo .strava_refresh com o novo refresh_token retornado.
    """
    print("Strava: renovando token...", flush=True)
    client_id = os.getenv("STRAVA_CLIENT_ID", "").strip()
    client_secret = os.getenv("STRAVA_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise StravaError(
            "STRAVA_CLIENT_ID e STRAVA_CLIENT_SECRET devem estar definidos no .env"
        )

    refresh_token = _get_refresh_token()
    payload = {
        "client_id": client_id,
        "client_secret": client_secret,
        "refresh_token": refresh_token,
        "grant_type": "refresh_token",
    }
    _debug(f"POST {STRAVA_OAUTH_URL} client_id len={len(client_id)} refresh_token len={len(refresh_token)}")

    try:
        resp = requests.post(
            STRAVA_OAUTH_URL,
            data=payload,
            headers={"Content-Type": "application/x-www-form-urlencoded"},
            timeout=15,
        )
    except requests.RequestException as e:
        raise StravaError(f"Erro de rede ao renovar token: {e}") from e

    data = resp.json() if resp.text else {}

    if resp.status_code != 200:
        msg = data.get("message", resp.text or f"HTTP {resp.status_code}")
        _debug(f"Strava resp {resp.status_code}: {resp.text}")
        raise StravaError(
            f"Falha ao renovar token Strava: {msg}",
            status_code=resp.status_code,
            response_body=resp.text,
        )

    access_token = data.get("access_token")
    new_refresh_token = data.get("refresh_token")
    if not access_token:
        raise StravaError("Resposta do Strava não contém access_token")

    if new_refresh_token:
        _save_refresh_token(new_refresh_token)

    return access_token


def get_activity(activity_id: int) -> dict:
    """
    Busca uma atividade pelo ID: GET /api/v3/activities/{id}.
    Retorna o JSON bruto da API (dict).
    """
    token = refresh_access_token()
    url = f"{STRAVA_API_BASE}/activities/{activity_id}"

    try:
        resp = requests.get(
            url,
            headers={"Authorization": f"Bearer {token}"},
            timeout=15,
        )
    except requests.RequestException as e:
        raise StravaError(f"Erro de rede ao buscar atividade: {e}") from e

    if resp.status_code == 401:
        raise StravaError(
            "Token Strava inválido ou expirado. Verifique STRAVA_REFRESH_TOKEN.",
            status_code=401,
        )
    if resp.status_code == 404:
        raise StravaError(
            f"Atividade {activity_id} não encontrada ou sem permissão.",
            status_code=404,
        )
    if resp.status_code == 429:
        raise StravaError(
            "Limite de requisições Strava excedido. Tente novamente mais tarde.",
            status_code=429,
        )
    if resp.status_code != 200:
        raise StravaError(
            f"Erro Strava: HTTP {resp.status_code}",
            status_code=resp.status_code,
            response_body=resp.text,
        )

    return resp.json()


def _strava_get(url: str, params: dict | None = None) -> requests.Response:
    """GET autenticado na API v3 (reutiliza token)."""
    token = refresh_access_token()
    return requests.get(
        url,
        headers={"Authorization": f"Bearer {token}"},
        params=params or {},
        timeout=15,
    )


def _handle_strava_list_response(resp: requests.Response, context: str) -> list:
    """Trata erros comuns em GET que devolvem JSON array."""
    if resp.status_code == 401:
        raise StravaError(
            "Token Strava inválido ou expirado. Verifique STRAVA_REFRESH_TOKEN.",
            status_code=401,
        )
    if resp.status_code == 429:
        raise StravaError(
            "Limite de requisições Strava excedido. Tente novamente mais tarde.",
            status_code=429,
        )
    if resp.status_code != 200:
        raise StravaError(
            f"Erro Strava ({context}): HTTP {resp.status_code}",
            status_code=resp.status_code,
            response_body=resp.text,
        )
    data = resp.json()
    if not isinstance(data, list):
        raise StravaError(
            f"Resposta inesperada do Strava em {context}: não é uma lista.",
            status_code=502,
            response_body=resp.text,
        )
    return data


def list_athlete_activities(
    page: int = 1,
    per_page: int = 30,
    before: int | None = None,
    after: int | None = None,
    only_run: bool = False,
) -> list[dict]:
    """
    Lista atividades do atleta autenticado.
    GET https://www.strava.com/api/v3/athlete/activities

    :param page: página (default 1)
    :param per_page: itens por página (1–200; Strava limita a 200)
    :param before: epoch; atividades anteriores a essa data
    :param after: epoch; atividades posteriores a essa data
    :param only_run: se True, mantém só corrida (sport_type/type Run ou VirtualRun)
    """
    per_page = max(1, min(int(per_page), 200))
    page = max(1, int(page))
    url = f"{STRAVA_API_BASE}/athlete/activities"
    params: dict = {"page": page, "per_page": per_page}
    if before is not None:
        params["before"] = int(before)
    if after is not None:
        params["after"] = int(after)

    try:
        resp = _strava_get(url, params)
    except requests.RequestException as e:
        raise StravaError(f"Erro de rede ao listar atividades: {e}") from e

    activities = _handle_strava_list_response(resp, "athlete/activities")
    if not only_run:
        return activities

    return [a for a in activities if _is_run_activity(a)]


def _is_run_activity(activity: dict) -> bool:
    """Corrida no Strava: Run ou VirtualRun (sport_type ou type legado)."""
    sport = (activity.get("sport_type") or activity.get("type") or "").strip()
    return sport.lower() in ("run", "virtualrun")
