import pytest
from unittest.mock import patch, MagicMock
from app import app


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
