import pytest
from unittest.mock import patch, MagicMock
from app import app
from strava_client import StravaError


@pytest.fixture
def client():
    """Cria um cliente de teste para a aplicação Flask"""
    app.config['TESTING'] = True
    with app.test_client() as client:
        yield client


class TestAnalyzeEndpoint:
    """Testes para o endpoint /analyze"""
    
    @patch('app.analyze_training')
    def test_analyze_endpoint_sucesso(self, mock_analyze, client):
        """Testa endpoint com sucesso"""
        mock_analyze.return_value = {
            "status": "ok",
            "alerts": [],
            "insights": [],
            "summary": "Treino dentro do esperado.",
            "explanation": "Análise gerada."
        }
        
        response = client.post(
            '/analyze',
            json={
                "training_type": "rodagem leve",
                "avg_hr": 140,
                "cadence": 170
            },
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "ok"
        assert "explanation" in data
        mock_analyze.assert_called_once()
    
    @patch('app.analyze_training')
    def test_analyze_endpoint_com_alertas(self, mock_analyze, client):
        """Testa endpoint com alertas"""
        mock_analyze.return_value = {
            "status": "attention",
            "alerts": ["Frequência cardíaca elevada para uma rodagem leve."],
            "insights": [],
            "summary": "Treino exige atenção.",
            "explanation": "Análise com alertas."
        }
        
        response = client.post(
            '/analyze',
            json={
                "training_type": "rodagem leve",
                "avg_hr": 160,
                "cadence": 170
            },
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert data["status"] == "attention"
        assert len(data["alerts"]) == 1
    
    @patch('app.analyze_training')
    def test_analyze_endpoint_com_api_error(self, mock_analyze, client):
        """Testa endpoint quando há erro da API"""
        mock_analyze.return_value = {
            "status": "ok",
            "alerts": [],
            "insights": [],
            "summary": "Treino dentro do esperado.",
            "explanation": "Erro na API.",
            "api_error": {
                "code": "insufficient_quota",
                "message": "Quota esgotada",
                "type": "insufficient_quota"
            }
        }
        
        response = client.post(
            '/analyze',
            json={
                "training_type": "rodagem leve",
                "avg_hr": 140,
                "cadence": 170
            },
            content_type='application/json'
        )
        
        assert response.status_code == 200
        data = response.get_json()
        assert "api_error" in data
    
    def test_analyze_endpoint_sem_body(self, client):
        """Testa endpoint sem body JSON - deve aceitar dict vazio"""
        with patch('app.analyze_training') as mock_analyze:
            mock_analyze.return_value = {
                "status": "ok",
                "alerts": [],
                "insights": [],
                "summary": "Treino dentro do esperado.",
                "explanation": "Análise básica."
            }
            
            # Usando force=True, o Flask aceita mesmo sem body
            response = client.post(
                '/analyze',
                content_type='application/json',
                data='{}'
            )
            
            assert response.status_code == 200
            mock_analyze.assert_called_once()
    
    def test_analyze_endpoint_metodo_get_nao_permitido(self, client):
        """Testa que GET não é permitido"""
        response = client.get('/analyze')
        assert response.status_code == 405  # Method Not Allowed
    
    def test_analyze_endpoint_rota_inexistente(self, client):
        """Testa rota inexistente"""
        response = client.post('/rota_inexistente')
        assert response.status_code == 404


class TestAnalyzeStravaEndpoint:
    """Testes para o endpoint POST /analyze/strava."""

    @patch("app.analyze_training")
    @patch("app.get_activity")
    def test_analyze_strava_sucesso(self, mock_get_activity, mock_analyze, client):
        """Com activity_id válido retorna strava_ok, análise e explanation (Gemini)."""
        mock_get_activity.return_value = {
            "id": 12345,
            "name": "Manhã 5k",
            "type": "Run",
            "distance": 5000,
            "moving_time": 1800,
            "average_heartrate": 150,
            "average_cadence": 88,
        }
        mock_analyze.return_value = {
            "status": "ok",
            "alerts": [],
            "insights": [],
            "summary": "Treino dentro do esperado.",
            "explanation": "Bom treino.",
        }
        response = client.post(
            "/analyze/strava",
            json={"activity_id": 12345},
            content_type="application/json",
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["strava_ok"] is True
        assert data["status"] == "ok"
        assert "explanation" in data
        mock_get_activity.assert_called_once_with(12345)
        mock_analyze.assert_called_once()
        call_args = mock_analyze.call_args[0][0]
        assert call_args.get("source") == "strava"
        assert call_args.get("strava_activity_id") == 12345

    @patch("app.analyze_training")
    @patch("app.get_activity")
    def test_analyze_strava_openai_falha_retorna_strava_ok_e_openai_error(
        self, mock_get_activity, mock_analyze, client
    ):
        """Quando Gemini falha, resposta indica strava_ok e openai_error."""
        mock_get_activity.return_value = {"id": 1, "type": "Run", "distance": 5000}
        mock_analyze.return_value = {
            "status": "ok",
            "alerts": [],
            "insights": [],
            "summary": "Ok",
            "explanation": "Erro na API.",
            "api_error": {"code": "invalid_request_error", "message": "API key missing"},
        }
        response = client.post(
            "/analyze/strava",
            json={"activity_id": 1},
            content_type="application/json",
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["strava_ok"] is True
        assert "openai_error" in data
        assert data["openai_error"]["code"] == "invalid_request_error"

    def test_analyze_strava_sem_activity_id(self, client):
        """Sem activity_id retorna 400."""
        response = client.post(
            "/analyze/strava",
            json={},
            content_type="application/json",
        )
        assert response.status_code == 400
        data = response.get_json()
        assert data["code"] == "missing_activity_id"
        assert "activity_id" in data["error"].lower()

    def test_analyze_strava_activity_id_invalido(self, client):
        """activity_id não inteiro retorna 400."""
        response = client.post(
            "/analyze/strava",
            json={"activity_id": "abc"},
            content_type="application/json",
        )
        assert response.status_code == 400
        data = response.get_json()
        assert data["code"] == "invalid_activity_id"

    @patch("app.get_activity")
    def test_analyze_strava_atividade_nao_encontrada(self, mock_get_activity, client):
        """Strava 404 retorna 404 com body JSON."""
        mock_get_activity.side_effect = StravaError(
            "Atividade 999 não encontrada.",
            status_code=404,
        )
        response = client.post(
            "/analyze/strava",
            json={"activity_id": 999},
            content_type="application/json",
        )
        assert response.status_code == 404
        data = response.get_json()
        assert data["code"] == "strava_error"
        assert data.get("status_code") == 404


class TestStravaRecentRunsEndpoint:
    """GET /strava/activities/recent-runs"""

    @patch("app.list_athlete_activities")
    def test_retorna_somente_corridas(self, mock_list, client):
        mock_list.return_value = [{"id": 1, "sport_type": "Run", "name": "Easy"}]
        response = client.get("/strava/activities/recent-runs?per_page=10&page=1")
        assert response.status_code == 200
        data = response.get_json()
        assert data["count"] == 1
        assert len(data["activities"]) == 1
        mock_list.assert_called_once()
        call_kw = mock_list.call_args[1]
        assert call_kw["only_run"] is True
        assert call_kw["per_page"] == 10
        assert call_kw["page"] == 1

    @patch("app.list_athlete_activities")
    def test_strava_erro(self, mock_list, client):
        mock_list.side_effect = StravaError("falha", status_code=502)
        response = client.get("/strava/activities/recent-runs")
        assert response.status_code == 502
        data = response.get_json()
        assert data["code"] == "strava_error"


class TestAnalyzeStravaRecentRunsEndpoint:
    """POST /analyze/strava/recent-runs"""

    @patch("app.analyze_recent_runs")
    @patch("app.list_athlete_activities")
    def test_sucesso_retorna_training_rows_e_analise(
        self, mock_list, mock_analyze, client
    ):
        mock_list.return_value = [
            {
                "id": 99,
                "name": "Easy",
                "type": "Run",
                "distance": 5000,
                "moving_time": 1800,
                "average_heartrate": 140,
                "average_cadence": 85,
            }
        ]
        mock_analyze.return_value = {
            "status": "ok",
            "alerts": [],
            "insights": [],
            "summary": "Análise das corridas recentes.",
            "explanation": "Texto agregado.",
        }
        response = client.post(
            "/analyze/strava/recent-runs",
            json={"per_page": 10, "page": 1},
            content_type="application/json",
        )
        assert response.status_code == 200
        data = response.get_json()
        assert data["strava_ok"] is True
        assert data["count"] == 1
        assert len(data["training_rows"]) == 1
        assert data["training_rows"][0].get("strava_activity_id") == 99
        assert data["explanation"] == "Texto agregado."
        mock_list.assert_called_once_with(
            page=1, per_page=10, before=None, after=None, only_run=True
        )
        mock_analyze.assert_called_once()
        rows_arg = mock_analyze.call_args[0][0]
        assert len(rows_arg) == 1
        assert rows_arg[0]["strava_activity_id"] == 99

    @patch("app.list_athlete_activities")
    def test_strava_erro(self, mock_list, client):
        mock_list.side_effect = StravaError("token inválido", status_code=401)
        response = client.post("/analyze/strava/recent-runs", json={})
        assert response.status_code == 401
        assert response.get_json()["code"] == "strava_error"

    @patch("app.analyze_recent_runs")
    @patch("app.list_athlete_activities")
    def test_gemini_excecao_retorna_503(self, mock_list, mock_analyze, client):
        mock_list.return_value = [{"id": 1, "type": "Run", "distance": 1000}]
        mock_analyze.side_effect = RuntimeError("falha Gemini")
        response = client.post("/analyze/strava/recent-runs")
        assert response.status_code == 503
        body = response.get_json()
        assert body["strava_ok"] is True
        assert body["openai_error"]["code"] == "gemini_exception"

    @patch("app.analyze_recent_runs")
    @patch("app.list_athlete_activities")
    def test_api_error_no_gemini_inclui_openai_error(
        self, mock_list, mock_analyze, client
    ):
        mock_list.return_value = [{"id": 1, "type": "Run", "distance": 1000}]
        mock_analyze.return_value = {
            "status": "ok",
            "alerts": [],
            "insights": [],
            "summary": "x",
            "explanation": "fallback",
            "api_error": {"code": "quota_exceeded", "message": "q"},
        }
        response = client.post("/analyze/strava/recent-runs")
        assert response.status_code == 200
        data = response.get_json()
        assert "openai_error" in data
        assert data["openai_error"]["code"] == "quota_exceeded"
