"""Convert between SQLAlchemy ORM objects and Pydantic response models."""
from uuid import UUID

from db_models import Game as DbGame
from db_models import Round as DbRound
from db_models import RoundImage as DbRoundImage
from models import Game, Round, RoundImage


def orm_image_to_pydantic(img: DbRoundImage) -> RoundImage:
    return RoundImage(
        id=UUID(img.id),
        image=img.image,
        image_description=img.image_description,
        mimetype=img.mimetype,
        x_dim=img.x_dim,
        y_dim=img.y_dim,
    )


def orm_round_to_pydantic(rnd: DbRound) -> Round:
    return Round(
        id=UUID(rnd.id),
        created_at=rnd.created_at,
        round_description=rnd.description,
        primary_score_player_one=rnd.primary_score_player_one,
        primary_score_player_two=rnd.primary_score_player_two,
        secondary_score_player_one=rnd.secondary_score_player_one,
        secondary_score_player_two=rnd.secondary_score_player_two,
        images=[orm_image_to_pydantic(img) for img in rnd.images],
    )


def orm_game_to_pydantic(game: DbGame) -> Game:
    return Game(
        id=UUID(game.id),
        created_at=game.created_at,
        title=game.title,
        game_description=game.description,
        player_one_name=game.player_one,
        player_two_name=game.player_two,
        player_one_battle_ready=game.painted_one,
        player_two_battle_ready=game.painted_two,
        game_finished=game.finished,
        rounds=[orm_round_to_pydantic(r) for r in game.rounds],
    )
