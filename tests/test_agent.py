import pytest
from unittest.mock import Mock, patch, MagicMock
from agent import analyze_recent_runs, analyze_training, generate_explanation


class TestAnalyzeTraining:
    """Testes para a função analyze_training"""
    
    def test_treino_ok_sem_alertas(self):
        """Testa treino dentro do esperado"""
        training_data = {
            "training_type": "rodagem leve",
            "avg_hr": 140,
            "cadence": 170
        }
        
        with patch('agent.generate_explanation') as mock_explanation:
            mock_explanation.return_value = "Treino executado corretamente."
            
            result = analyze_training(training_data)
            
            assert result["status"] == "ok"
            assert result["summary"] == "Treino dentro do esperado."
            assert len(result["alerts"]) == 0
            assert len(result["insights"]) == 0
            assert "explanation" in result
    
    def test_alerta_frequencia_cardiaca_elevada(self):
        """Testa alerta quando FC está alta para rodagem leve"""
        training_data = {
            "training_type": "rodagem leve",
            "avg_hr": 160,
            "cadence": 170
        }
        
        with patch('agent.generate_explanation') as mock_explanation:
            mock_explanation.return_value = "FC elevada detectada."
            
            result = analyze_training(training_data)
            
            assert result["status"] == "attention"
            assert result["summary"] == "Treino exige atenção."
            assert len(result["alerts"]) == 1
            assert "Frequência cardíaca elevada" in result["alerts"][0]
    
    def test_insight_cadencia_baixa(self):
        """Testa insight quando cadência está abaixo do ideal"""
        training_data = {
            "training_type": "rodagem leve",
            "avg_hr": 140,
            "cadence": 160
        }
        
        with patch('agent.generate_explanation') as mock_explanation:
            mock_explanation.return_value = "Cadência pode ser melhorada."
            
            result = analyze_training(training_data)
            
            assert result["status"] == "ok"
            assert len(result["insights"]) == 1
            assert "Cadência abaixo do ideal" in result["insights"][0]
    
    def test_multiplos_problemas(self):
        """Testa quando há múltiplos alertas e insights"""
        training_data = {
            "training_type": "rodagem leve",
            "avg_hr": 160,
            "cadence": 160
        }
        
        with patch('agent.generate_explanation') as mock_explanation:
            mock_explanation.return_value = "Múltiplos pontos de atenção."
            
            result = analyze_training(training_data)
            
            assert result["status"] == "attention"
            assert len(result["alerts"]) == 1
            assert len(result["insights"]) == 1
    
    def test_dados_vazios(self):
        """Testa comportamento com dados vazios"""
        training_data = {}
        
        with patch('agent.generate_explanation') as mock_explanation:
            mock_explanation.return_value = "Análise básica."
            
            result = analyze_training(training_data)
            
            assert result["status"] == "ok"
            assert len(result["alerts"]) == 0
    
    def test_api_error_retornado(self):
        """Testa quando a API retorna erro"""
        training_data = {
            "training_type": "rodagem leve",
            "avg_hr": 140,
            "cadence": 170
        }
        
        with patch('agent.generate_explanation') as mock_explanation:
            mock_explanation.return_value = {
                "explanation": "Erro na API.",
                "error": {
                    "code": "insufficient_quota",
                    "message": "Quota esgotada",
                    "type": "insufficient_quota"
                }
            }
            
            result = analyze_training(training_data)
            
            assert "api_error" in result
            assert result["api_error"]["code"] == "insufficient_quota"


class TestGenerateExplanation:
    """Testes para a função generate_explanation"""
    
    @patch('agent._get_gemini_client')
    def test_geracao_explicacao_sucesso(self, mock_get_client):
        """Testa geração de explicação com sucesso (Gemini)"""
        training_data = {"training_type": "rodagem leve"}
        rule_analysis = {"status": "ok", "alerts": [], "insights": []}
        mock_response = MagicMock()
        mock_response.text = "Treino executado corretamente."
        mock_get_client.return_value.models.generate_content.return_value = mock_response
        result = generate_explanation(training_data, rule_analysis)
        assert result == "Treino executado corretamente."
        mock_get_client.return_value.models.generate_content.assert_called_once()

    @patch('agent._get_gemini_client')
    def test_erro_quota_insuficiente(self, mock_get_client):
        """Testa tratamento de erro de quota/cota (Gemini)"""
        training_data = {"training_type": "rodagem leve"}
        rule_analysis = {"status": "ok", "alerts": [], "insights": []}
        mock_get_client.return_value.models.generate_content.side_effect = Exception(
            "429 quota exceeded"
        )
        result = generate_explanation(training_data, rule_analysis)
        assert isinstance(result, dict)
        assert result["error"]["code"] == "quota_exceeded"

    @patch('agent._get_gemini_client')
    def test_erro_generico_api(self, mock_get_client):
        """Testa tratamento de erro genérico da API (Gemini)"""
        training_data = {"training_type": "rodagem leve"}
        rule_analysis = {"status": "ok", "alerts": [], "insights": []}
        mock_get_client.return_value.models.generate_content.side_effect = Exception(
            "403 Forbidden api_key invalid"
        )
        result = generate_explanation(training_data, rule_analysis)
        assert isinstance(result, dict)
        assert result["error"]["type"] == "api_error"

    @patch('agent._get_gemini_client')
    def test_erro_generico_exception(self, mock_get_client):
        """Testa tratamento de exceção genérica"""
        training_data = {"training_type": "rodagem leve"}
        rule_analysis = {"status": "ok", "alerts": [], "insights": []}
        mock_get_client.return_value.models.generate_content.side_effect = Exception(
            "Erro inesperado"
        )
        result = generate_explanation(training_data, rule_analysis)
        assert isinstance(result, dict)
        assert result["error"]["type"] == "general_error"
        assert result["error"]["code"] == "unknown"


class TestAnalyzeRecentRuns:
    """analyze_recent_runs: lista vazia não chama Gemini."""

    def test_lista_vazia_sem_chamada_gemini(self):
        with patch("agent.generate_explanation_recent_runs") as mock_gen:
            r = analyze_recent_runs([])
            assert r["summary"] == "Nenhuma corrida na lista."
            mock_gen.assert_not_called()

    def test_com_dados_chama_gemini(self):
        rows = [{"training_type": "rodagem leve", "avg_hr": 140, "cadence": 170}]
        with patch("agent.generate_explanation_recent_runs", return_value="ok"):
            r = analyze_recent_runs(rows)
            assert r["explanation"] == "ok"
            assert r["status"] == "ok"
