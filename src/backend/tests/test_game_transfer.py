"""Unit tests for game_transfer export/import logic."""
import base64
import json
from unittest.mock import MagicMock, patch
from uuid import uuid4

import pytest

from models import Game, Round, RoundImage
from services.game_transfer import export_games, import_games

VALID_B64 = base64.b64encode(b"img").decode()


def make_image() -> RoundImage:
    return RoundImage(image=VALID_B64, mimetype="image/png", x_dim=10, y_dim=10)


def make_round(**score_kwargs) -> Round:
    defaults = dict(
        primary_score_player_one=0,
        primary_score_player_two=0,
        secondary_score_player_one=0,
        secondary_score_player_two=0,
    )
    defaults.update(score_kwargs)
    return Round(**defaults)


def make_game(rounds: list[Round] | None = None) -> Game:
    return Game(title="Test Game", rounds=rounds or [])


# --- export_games ---


class TestExportGames:
    def test_export_empty_list(self):
        result = export_games([])
        assert json.loads(result) == []

    def test_export_single_game(self):
        game = make_game()
        result = export_games([game])
        data = json.loads(result)
        assert len(data) == 1
        assert data[0]["title"] == "Test Game"
        assert "id" in data[0]
        assert "rounds" in data[0]

    def test_export_multiple_games(self):
        games = [make_game(), make_game()]
        result = export_games(games)
        data = json.loads(result)
        assert len(data) == 2

    def test_export_includes_rounds_and_images(self):
        img = make_image()
        rnd = make_round(images=[img])
        game = make_game(rounds=[rnd])
        result = export_games([game])
        data = json.loads(result)
        assert len(data[0]["rounds"]) == 1
        assert len(data[0]["rounds"][0]["images"]) == 1
        assert data[0]["rounds"][0]["images"][0]["mimetype"] == "image/png"

    def test_export_is_valid_json_string(self):
        game = make_game()
        result = export_games([game])
        assert isinstance(result, str)
        json.loads(result)  # should not raise


# --- import_games validation (mocked DB) ---


class TestImportGamesValidation:
    """Test the validation logic of import_games without hitting a real DB.

    We patch SessionLocal to return a mock session whose query chain
    returns an empty list (no existing games).
    """

    def _mock_session(self):
        mock_db = MagicMock()
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_filter.all.return_value = []
        mock_query.filter.return_value = mock_filter
        mock_db.query.return_value = mock_query
        return mock_db

    def _run_import(self, games: list[Game]):
        mock_db = self._mock_session()
        user = MagicMock()
        user.id = "user-1"
        with patch("services.game_transfer.SessionLocal", return_value=mock_db):
            return import_games(games, user)

    def test_import_single_valid_game(self):
        game = make_game()
        result = self._run_import([game])
        assert len(result) == 1

    def test_import_empty_list(self):
        result = self._run_import([])
        assert result == []

    def test_import_duplicate_game_ids_in_payload_rejected(self):
        game_id = uuid4()
        g1 = make_game()
        g1.id = game_id
        g2 = make_game()
        g2.id = game_id
        with pytest.raises(ValueError, match="more than once"):
            self._run_import([g1, g2])

    def test_import_game_with_too_many_rounds_rejected(self):
        from models import MAX_ROUNDS
        rounds = [make_round() for _ in range(MAX_ROUNDS + 1)]
        game = make_game(rounds=rounds)
        with pytest.raises(ValueError, match=f"more than {MAX_ROUNDS} rounds"):
            self._run_import([game])

    def test_import_duplicate_round_ids_rejected(self):
        round_id = uuid4()
        r1 = make_round()
        r1.id = round_id
        r2 = make_round()
        r2.id = round_id
        game = make_game(rounds=[r1, r2])
        with pytest.raises(ValueError, match="Round ID appears more than once"):
            self._run_import([game])

    def test_import_duplicate_image_ids_rejected(self):
        img_id = uuid4()
        img1 = make_image()
        img1.id = img_id
        img2 = make_image()
        img2.id = img_id
        rnd = make_round(images=[img1, img2])
        game = make_game(rounds=[rnd])
        with pytest.raises(ValueError, match="Image ID appears more than once"):
            self._run_import([game])

    def test_import_scores_above_total_max_rejected(self):
        from models import MAX_TOTAL_SCORE
        # Bypass per-round validation to test total-score enforcement
        rnd = Round.model_construct(primary_score_player_one=MAX_TOTAL_SCORE + 1,
                                     primary_score_player_two=0,
                                     secondary_score_player_one=0,
                                     secondary_score_player_two=0)
        game = make_game(rounds=[rnd])
        with pytest.raises(ValueError, match="primary_score_player_one"):
            self._run_import([game])

    def test_import_existing_game_id_rejected(self):
        """If a game ID already exists in the DB, import should reject it."""
        game = make_game()
        mock_db = MagicMock()
        mock_query = MagicMock()
        mock_filter = MagicMock()
        mock_filter.all.return_value = [(str(game.id),)]
        mock_query.filter.return_value = mock_filter
        mock_db.query.return_value = mock_query
        user = MagicMock()
        user.id = "user-1"
        with patch("services.game_transfer.SessionLocal", return_value=mock_db):
            with pytest.raises(ValueError, match="already exists"):
                import_games([game], user)
