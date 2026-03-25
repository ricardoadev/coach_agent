"""Testes do cliente Strava (v1 — com mocks da API)."""
import pytest
from unittest.mock import patch, MagicMock

from strava_client import (
    refresh_access_token,
    get_activity,
    list_athlete_activities,
    _is_run_activity,
    StravaError,
)


class TestRefreshAccessToken:
    """Testes para refresh_access_token."""

    @patch("strava_client.requests.post")
    @patch("strava_client._get_refresh_token")
    def test_retorna_access_token_apos_refresh(self, mock_get_refresh, mock_post):
        """Com credenciais e refresh token, retorna o access_token da resposta."""
        mock_get_refresh.return_value = "meu_refresh_token"
        mock_post.return_value = MagicMock(
            status_code=200,
            text='{"access_token":"x"}',  # truthy para que resp.json() seja usado
            json=MagicMock(return_value={
                "access_token": "novo_access_123",
                "refresh_token": "novo_refresh_456",
                "expires_at": 1234567890,
            }),
        )
        with patch.dict("os.environ", {
            "STRAVA_CLIENT_ID": "123",
            "STRAVA_CLIENT_SECRET": "secret",
        }, clear=False):
            result = refresh_access_token()
        assert result == "novo_access_123"
        mock_post.assert_called_once()
        call_data = mock_post.call_args.kwargs["data"]
        assert call_data["grant_type"] == "refresh_token"
        assert call_data["refresh_token"] == "meu_refresh_token"

    def test_erro_sem_client_id_e_secret(self):
        """Sem STRAVA_CLIENT_ID ou STRAVA_CLIENT_SECRET, levanta StravaError."""
        with patch.dict("os.environ", {"STRAVA_CLIENT_ID": "", "STRAVA_CLIENT_SECRET": ""}, clear=False):
            with pytest.raises(StravaError) as exc_info:
                refresh_access_token()
        assert "STRAVA_CLIENT_ID" in str(exc_info.value)

    @patch("strava_client.requests.post")
    @patch("strava_client._get_refresh_token")
    def test_erro_quando_strava_retorna_401(self, mock_get_refresh, mock_post):
        """Resposta 401 do oauth/token levanta StravaError."""
        mock_get_refresh.return_value = "refresh"
        mock_post.return_value = MagicMock(
            status_code=401,
            text='{"message": "Invalid refresh token"}',
            json=MagicMock(return_value={"message": "Invalid refresh token"}),
        )
        with patch.dict("os.environ", {"STRAVA_CLIENT_ID": "1", "STRAVA_CLIENT_SECRET": "s"}, clear=False):
            with pytest.raises(StravaError) as exc_info:
                refresh_access_token()
        assert exc_info.value.status_code == 401


class TestGetActivity:
    """Testes para get_activity."""

    @patch("strava_client.requests.get")
    @patch("strava_client.refresh_access_token")
    def test_retorna_dict_da_atividade(self, mock_refresh, mock_get):
        """Com token válido, retorna o JSON da atividade."""
        mock_refresh.return_value = "token_ok"
        mock_get.return_value = MagicMock(
            status_code=200,
            json=MagicMock(return_value={
                "id": 12345,
                "name": "Manhã 5k",
                "type": "Run",
                "distance": 5000.0,
                "moving_time": 1800,
                "average_heartrate": 150.0,
                "average_cadence": 88.0,
            }),
        )
        result = get_activity(12345)
        assert result["id"] == 12345
        assert result["name"] == "Manhã 5k"
        assert result["type"] == "Run"
        mock_get.assert_called_once()
        assert "Bearer token_ok" in mock_get.call_args.kwargs["headers"]["Authorization"]

    @patch("strava_client.requests.get")
    @patch("strava_client.refresh_access_token")
    def test_404_atividade_nao_encontrada(self, mock_refresh, mock_get):
        """Resposta 404 levanta StravaError com status_code 404."""
        mock_refresh.return_value = "token"
        mock_get.return_value = MagicMock(status_code=404, text="Not Found")
        with pytest.raises(StravaError) as exc_info:
            get_activity(999999)
        assert exc_info.value.status_code == 404
        assert "não encontrada" in str(exc_info.value).lower()

    @patch("strava_client.requests.get")
    @patch("strava_client.refresh_access_token")
    def test_429_rate_limit(self, mock_refresh, mock_get):
        """Resposta 429 levanta StravaError."""
        mock_refresh.return_value = "token"
        mock_get.return_value = MagicMock(status_code=429, text="Too Many Requests")
        with pytest.raises(StravaError) as exc_info:
            get_activity(1)
        assert exc_info.value.status_code == 429


class TestListAthleteActivities:
    """Testes para list_athlete_activities."""

    @patch("strava_client.requests.get")
    @patch("strava_client.refresh_access_token")
    def test_retorna_lista(self, mock_refresh, mock_get):
        """Retorna lista JSON da API."""
        mock_refresh.return_value = "tok"
        mock_get.return_value = MagicMock(
            status_code=200,
            json=MagicMock(return_value=[
                {"id": 1, "name": "A", "sport_type": "Run"},
                {"id": 2, "name": "B", "sport_type": "Ride"},
            ]),
            text="[]",
        )
        out = list_athlete_activities(page=1, per_page=2, only_run=False)
        assert len(out) == 2
        mock_get.assert_called_once()
        assert "athlete/activities" in mock_get.call_args[0][0]
        params = mock_get.call_args.kwargs["params"]
        assert params["page"] == 1
        assert params["per_page"] == 2

    @patch("strava_client.requests.get")
    @patch("strava_client.refresh_access_token")
    def test_only_run_filtra(self, mock_refresh, mock_get):
        """only_run=True mantém só Run e VirtualRun."""
        mock_refresh.return_value = "tok"
        mock_get.return_value = MagicMock(
            status_code=200,
            json=MagicMock(return_value=[
                {"id": 1, "sport_type": "Run"},
                {"id": 2, "sport_type": "Ride"},
                {"id": 3, "type": "VirtualRun"},
            ]),
            text="[]",
        )
        out = list_athlete_activities(only_run=True)
        assert len(out) == 2
        assert {a["id"] for a in out} == {1, 3}


def test_is_run_activity():
    assert _is_run_activity({"sport_type": "Run"})
    assert _is_run_activity({"type": "VirtualRun"})
    assert not _is_run_activity({"sport_type": "Ride"})
