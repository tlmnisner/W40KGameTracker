import json

from fastapi.encoders import jsonable_encoder
from sqlalchemy.orm import Session

from database import SessionLocal
from db_models import Game as DbGame
from db_models import Round as DbRound
from db_models import RoundImage as DbRoundImage
from db_models import User
from models import MAX_ROUNDS, Game
from services.round_service import validate_total_scores


def export_games(game_list: list[Game]) -> str:
    return json.dumps(jsonable_encoder(game_list))


def import_games(imported_games: list[Game], user: User) -> list[Game]:
    db: Session = SessionLocal()
    try:
        existing_ids = {
            row[0]
            for row in db.query(DbGame.id).filter(DbGame.owner_id == user.id).all()
        }
        imported_game_ids = [str(game.id) for game in imported_games]
        duplicate_game_ids = {
            game_id
            for game_id in imported_game_ids
            if imported_game_ids.count(game_id) > 1
        }
        if duplicate_id := next(iter(duplicate_game_ids), None):
            raise ValueError(f"Game ID already appears more than once: {duplicate_id}")
        if duplicate_id := next(
            (game_id for game_id in imported_game_ids if game_id in existing_ids),
            None,
        ):
            raise ValueError(f"Game ID already exists: {duplicate_id}")

        for game in imported_games:
            if len(game.rounds) > MAX_ROUNDS:
                raise ValueError(f"A game cannot have more than {MAX_ROUNDS} rounds")

            round_ids = [str(round_item.id) for round_item in game.rounds]
            duplicate_round_ids = {
                round_id for round_id in round_ids if round_ids.count(round_id) > 1
            }
            if duplicate_id := next(iter(duplicate_round_ids), None):
                raise ValueError(
                    f"Round ID appears more than once in game {game.id}: {duplicate_id}"
                )

            for round_item in game.rounds:
                image_ids = [str(image.id) for image in round_item.images]
                duplicate_image_ids = {
                    image_id
                    for image_id in image_ids
                    if image_ids.count(image_id) > 1
                }
                if duplicate_id := next(iter(duplicate_image_ids), None):
                    raise ValueError(
                        f"Image ID appears more than once in round {round_item.id}: "
                        f"{duplicate_id}"
                    )

            validate_total_scores(game.rounds)

        for game in imported_games:
            db_game = DbGame(
                id=str(game.id),
                owner_id=user.id,
                title=game.title,
                description=game.game_description,
                player_one=game.player_one_name,
                player_two=game.player_two_name,
                painted_one=game.player_one_battle_ready or False,
                painted_two=game.player_two_battle_ready or False,
                finished=game.game_finished,
                created_at=game.created_at,
            )
            for idx, round_item in enumerate(game.rounds):
                db_round = DbRound(
                    id=str(round_item.id),
                    game_id=str(game.id),
                    number=idx + 1,
                    description=round_item.round_description,
                    primary_score_player_one=round_item.primary_score_player_one,
                    primary_score_player_two=round_item.primary_score_player_two,
                    secondary_score_player_one=round_item.secondary_score_player_one,
                    secondary_score_player_two=round_item.secondary_score_player_two,
                    created_at=round_item.created_at,
                )
                for image in round_item.images:
                    db_round.images.append(
                        DbRoundImage(
                            id=str(image.id),
                            image=image.image,
                            image_description=image.image_description,
                            mimetype=image.mimetype,
                            x_dim=image.x_dim,
                            y_dim=image.y_dim,
                        )
                    )
                db_game.rounds.append(db_round)
            db.add(db_game)

        db.commit()
        return imported_games
    finally:
        db.close()
