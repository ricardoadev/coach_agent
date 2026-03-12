"""Testes do normalizador Strava → training_data."""
import pytest
from normalize import strava_activity_to_training_data


class TestStravaActivityToTrainingData:
    """Testes para strava_activity_to_training_data."""

    def test_run_completo(self):
        """Atividade Run com todos os campos preenchidos."""
        activity = {
            "id": 1234567890,
            "name": "Manhã 5k",
            "type": "Run",
            "distance": 5234.5,
            "moving_time": 1920,
            "total_elevation_gain": 45.0,
            "start_date": "2025-03-05T07:30:00Z",
            "average_heartrate": 152.3,
            "average_cadence": 88.0,
        }
        result = strava_activity_to_training_data(activity)
        assert result["training_type"] == "treino de tiro"
        assert result["avg_hr"] == 152.3
        assert result["cadence"] == 176.0  # Run: Strava cadência por pé → *2 = 88*2
        assert result["activity_name"] == "Manhã 5k"
        assert result["distance_km"] == 5.23
        assert result["moving_time_seconds"] == 1920
        assert result["pace_min_per_km"] == 6.1  # 1920/60 / 5.2345
        assert result["elevation_gain_m"] == 45.0
        assert result["start_date"] == "2025-03-05T07:30:00Z"
        assert result["source"] == "strava"
        assert result["strava_activity_id"] == 1234567890

    def test_virtual_run_mapeia_para_treino_de_tiro(self):
        """VirtualRun → treino de tiro."""
        activity = {"type": "VirtualRun", "distance": 3000, "moving_time": 900}
        result = strava_activity_to_training_data(activity)
        assert result["training_type"] == "treino de tiro"
        assert result["distance_km"] == 3.0
        assert result["pace_min_per_km"] == 5.0

    def test_ride_mapeia_para_ciclo(self):
        """Ride → ciclo."""
        activity = {"type": "Ride", "distance": 20000, "moving_time": 3600}
        result = strava_activity_to_training_data(activity)
        assert result["training_type"] == "ciclo"
        assert result["distance_km"] == 20.0

    def test_tipo_desconhecido_default_rodagem_leve(self):
        """Tipo não mapeado → rodagem leve."""
        activity = {"type": "TrailRun", "distance": 1000, "moving_time": 300}
        result = strava_activity_to_training_data(activity)
        assert result["training_type"] == "rodagem leve"

    def test_sem_fc_ni_cadencia(self):
        """Atividade sem heart rate nem cadência."""
        activity = {
            "id": 1,
            "name": "Corrida",
            "type": "Run",
            "distance": 5000,
            "moving_time": 1800,
        }
        result = strava_activity_to_training_data(activity)
        assert result["avg_hr"] is None
        assert result["cadence"] is None
        assert result["training_type"] == "treino de tiro"
        assert result["distance_km"] == 5.0
        assert result["pace_min_per_km"] == 6.0

    def test_cadence_ride_nao_dobra(self):
        """Ride: cadência não é multiplicada por 2."""
        activity = {"type": "Ride", "distance": 10000, "moving_time": 1800, "average_cadence": 80}
        result = strava_activity_to_training_data(activity)
        assert result["cadence"] == 80.0

    def test_campos_vazios_nao_quebram(self):
        """Dict mínimo não deve levantar exceção."""
        activity = {}
        result = strava_activity_to_training_data(activity)
        assert result["training_type"] == "rodagem leve"
        assert result["distance_km"] is None or result["distance_km"] == 0
        assert result["moving_time_seconds"] is None or result["moving_time_seconds"] == 0
        assert result["source"] == "strava"
