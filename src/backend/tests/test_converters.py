"""Unit tests for ORM-to-Pydantic converters."""
import base64
from datetime import datetime, timezone
from types import SimpleNamespace
from uuid import uuid4

from converters import orm_game_to_pydantic, orm_image_to_pydantic, orm_round_to_pydantic

VALID_B64 = base64.b64encode(b"img").decode()


def make_db_image(**overrides) -> SimpleNamespace:
    defaults = dict(
        id=str(uuid4()),
        image=VALID_B64,
        image_description="a photo",
        mimetype="image/png",
        x_dim=640,
        y_dim=480,
    )
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


def make_db_round(images=None, **overrides) -> SimpleNamespace:
    defaults = dict(
        id=str(uuid4()),
        created_at=datetime.now(timezone.utc),
        description="Round 1",
        primary_score_player_one=10,
        primary_score_player_two=5,
        secondary_score_player_one=15,
        secondary_score_player_two=8,
        images=images or [],
    )
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


def make_db_game(rounds=None, **overrides) -> SimpleNamespace:
    defaults = dict(
        id=str(uuid4()),
        created_at=datetime.now(timezone.utc),
        title="Test Game",
        description="desc",
        player_one="Alice",
        player_two="Bob",
        painted_one=True,
        painted_two=False,
        finished=False,
        rounds=rounds or [],
    )
    defaults.update(overrides)
    return SimpleNamespace(**defaults)


class TestOrmImageToPydantic:
    def test_converts_all_fields(self):
        db_img = make_db_image()
        result = orm_image_to_pydantic(db_img)
        assert str(result.id) == db_img.id
        assert result.image == db_img.image
        assert result.image_description == db_img.image_description
        assert result.mimetype == db_img.mimetype
        assert result.x_dim == db_img.x_dim
        assert result.y_dim == db_img.y_dim

    def test_none_description(self):
        db_img = make_db_image(image_description=None)
        result = orm_image_to_pydantic(db_img)
        assert result.image_description is None


class TestOrmRoundToPydantic:
    def test_converts_scores_and_description(self):
        db_round = make_db_round()
        result = orm_round_to_pydantic(db_round)
        assert str(result.id) == db_round.id
        assert result.round_description == db_round.description
        assert result.primary_score_player_one == db_round.primary_score_player_one
        assert result.primary_score_player_two == db_round.primary_score_player_two
        assert result.secondary_score_player_one == db_round.secondary_score_player_one
        assert result.secondary_score_player_two == db_round.secondary_score_player_two

    def test_converts_images(self):
        db_img = make_db_image()
        db_round = make_db_round(images=[db_img])
        result = orm_round_to_pydantic(db_round)
        assert len(result.images) == 1
        assert str(result.images[0].id) == db_img.id

    def test_empty_images(self):
        db_round = make_db_round(images=[])
        result = orm_round_to_pydantic(db_round)
        assert result.images == []


class TestOrmGameToPydantic:
    def test_converts_all_fields(self):
        db_game = make_db_game()
        result = orm_game_to_pydantic(db_game)
        assert str(result.id) == db_game.id
        assert result.title == db_game.title
        assert result.game_description == db_game.description
        assert result.player_one_name == db_game.player_one
        assert result.player_two_name == db_game.player_two
        assert result.player_one_battle_ready == db_game.painted_one
        assert result.player_two_battle_ready == db_game.painted_two
        assert result.game_finished == db_game.finished

    def test_converts_rounds(self):
        db_round = make_db_round()
        db_game = make_db_game(rounds=[db_round])
        result = orm_game_to_pydantic(db_game)
        assert len(result.rounds) == 1
        assert str(result.rounds[0].id) == db_round.id

    def test_empty_rounds(self):
        db_game = make_db_game(rounds=[])
        result = orm_game_to_pydantic(db_game)
        assert result.rounds == []

    def test_none_optional_fields(self):
        db_game = make_db_game(description=None, player_one=None, player_two=None)
        result = orm_game_to_pydantic(db_game)
        assert result.game_description is None
        assert result.player_one_name is None
        assert result.player_two_name is None
