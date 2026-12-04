"""Unit tests for Pydantic model validation in models.py."""
import base64

import pytest
from pydantic import ValidationError

from models import (
    Game,
    GameCreate,
    GameUpdate,
    MAX_SCORE_PER_ROUND,
    Round,
    RoundCreate,
    RoundImage,
    RoundImageUpdate,
    RoundUpdate,
)

VALID_B64 = base64.b64encode(b"fake-image-data").decode()


# --- RoundImage ---


class TestRoundImage:
    def test_valid_image(self):
        img = RoundImage(image=VALID_B64, mimetype="image/png", x_dim=100, y_dim=200)
        assert img.image == VALID_B64
        assert img.mimetype == "image/png"
        assert img.x_dim == 100
        assert img.y_dim == 200

    def test_invalid_base64_rejected(self):
        with pytest.raises(ValidationError, match="valid base64"):
            RoundImage(image="not-valid-base64!!!", mimetype="image/png", x_dim=10, y_dim=10)

    def test_non_image_mimetype_rejected(self):
        with pytest.raises(ValidationError, match="image type"):
            RoundImage(image=VALID_B64, mimetype="text/plain", x_dim=10, y_dim=10)

    def test_empty_image_rejected(self):
        with pytest.raises(ValidationError):
            RoundImage(image="", mimetype="image/png", x_dim=10, y_dim=10)

    def test_zero_dimensions_rejected(self):
        with pytest.raises(ValidationError):
            RoundImage(image=VALID_B64, mimetype="image/png", x_dim=0, y_dim=10)
        with pytest.raises(ValidationError):
            RoundImage(image=VALID_B64, mimetype="image/png", x_dim=10, y_dim=0)

    def test_optional_description_defaults_none(self):
        img = RoundImage(image=VALID_B64, mimetype="image/jpeg", x_dim=50, y_dim=50)
        assert img.image_description is None


# --- RoundImageUpdate ---


class TestRoundImageUpdate:
    def test_all_none_allowed(self):
        upd = RoundImageUpdate()
        assert upd.image is None
        assert upd.mimetype is None

    def test_none_image_allowed(self):
        """RoundImageUpdate allows None for image (means 'no change')."""
        upd = RoundImageUpdate(image=None)
        assert upd.image is None

    def test_none_mimetype_allowed(self):
        upd = RoundImageUpdate(mimetype=None)
        assert upd.mimetype is None

    def test_invalid_mimetype_rejected(self):
        with pytest.raises(ValidationError, match="image type"):
            RoundImageUpdate(mimetype="application/json")


# --- RoundCreate ---


class TestRoundCreate:
    def test_valid_round(self):
        r = RoundCreate(
            round_description="Round 1",
            primary_score_player_one=15,
            primary_score_player_two=10,
            secondary_score_player_one=5,
            secondary_score_player_two=0,
        )
        assert r.primary_score_player_one == 15

    def test_score_above_max_per_round_rejected(self):
        with pytest.raises(ValidationError):
            RoundCreate(
                primary_score_player_one=MAX_SCORE_PER_ROUND + 1,
                primary_score_player_two=0,
                secondary_score_player_one=0,
                secondary_score_player_two=0,
            )

    def test_negative_score_rejected(self):
        with pytest.raises(ValidationError):
            RoundCreate(
                primary_score_player_one=-1,
                primary_score_player_two=0,
                secondary_score_player_one=0,
                secondary_score_player_two=0,
            )

    def test_non_int_score_rejected_strict(self):
        with pytest.raises(ValidationError):
            RoundCreate(
                primary_score_player_one="10",  # type: ignore[arg-type]
                primary_score_player_two=0,
                secondary_score_player_one=0,
                secondary_score_player_two=0,
            )

    def test_float_score_rejected_strict(self):
        with pytest.raises(ValidationError):
            RoundCreate(
                primary_score_player_one=10.5,  # type: ignore[arg-type]
                primary_score_player_two=0,
                secondary_score_player_one=0,
                secondary_score_player_two=0,
            )

    def test_default_images_empty(self):
        r = RoundCreate(
            primary_score_player_one=0,
            primary_score_player_two=0,
            secondary_score_player_one=0,
            secondary_score_player_two=0,
        )
        assert r.images == []

    def test_with_images(self):
        img = RoundImage(image=VALID_B64, mimetype="image/png", x_dim=10, y_dim=10)
        r = RoundCreate(
            primary_score_player_one=0,
            primary_score_player_two=0,
            secondary_score_player_one=0,
            secondary_score_player_two=0,
            images=[img],
        )
        assert len(r.images) == 1


# --- RoundUpdate ---


class TestRoundUpdate:
    def test_all_fields_optional(self):
        upd = RoundUpdate()
        assert upd.round_description is None
        assert upd.primary_score_player_one is None

    def test_null_score_rejected(self):
        with pytest.raises(ValidationError, match="Score cannot be null"):
            RoundUpdate(primary_score_player_one=None)  # type: ignore[arg-type]

    def test_null_images_rejected(self):
        with pytest.raises(ValidationError, match="Images cannot be null"):
            RoundUpdate(images=None)  # type: ignore[arg-type]

    def test_score_above_max_rejected(self):
        with pytest.raises(ValidationError):
            RoundUpdate(primary_score_player_one=MAX_SCORE_PER_ROUND + 1)

    def test_partial_update(self):
        upd = RoundUpdate(round_description="Updated", primary_score_player_one=7)
        assert upd.round_description == "Updated"
        assert upd.primary_score_player_one == 7
        assert upd.primary_score_player_two is None


# --- GameCreate ---


class TestGameCreate:
    def test_valid_game(self):
        g = GameCreate(title="My Game")
        assert g.title == "My Game"
        assert g.game_finished is False

    def test_empty_title_rejected(self):
        with pytest.raises(ValidationError):
            GameCreate(title="")

    def test_full_game(self):
        g = GameCreate(
            title="Big Battle",
            game_description="Apocalypse",
            player_one_name="Alice",
            player_two_name="Bob",
            player_one_battle_ready=True,
            player_two_battle_ready=False,
            game_finished=False,
        )
        assert g.player_one_name == "Alice"
        assert g.player_one_battle_ready is True


# --- GameUpdate ---


class TestGameUpdate:
    def test_all_optional(self):
        upd = GameUpdate()
        assert upd.title is None

    def test_partial_update(self):
        upd = GameUpdate(game_finished=True)
        assert upd.game_finished is True
        assert upd.title is None

    def test_empty_title_rejected(self):
        with pytest.raises(ValidationError):
            GameUpdate(title="")


# --- Round (full model) ---


class TestRound:
    def test_has_id_and_created_at(self):
        r = Round(
            primary_score_player_one=0,
            primary_score_player_two=0,
            secondary_score_player_one=0,
            secondary_score_player_two=0,
        )
        assert r.id is not None
        assert r.created_at is not None


# --- Game (full model) ---


class TestGame:
    def test_has_id_rounds_and_created_at(self):
        g = Game(title="Test")
        assert g.id is not None
        assert g.created_at is not None
        assert g.rounds == []
