from uuid import UUID

from sqlalchemy.orm import Session

from converters import orm_game_to_pydantic
from database import SessionLocal
from db_models import Game as DbGame
from db_models import User
from models import Game, GameCreate, GameUpdate


def _get_session() -> Session:
    return SessionLocal()


def _get_owned_db_game(db: Session, game_id: UUID, user: User) -> DbGame:
    db_game = (
        db.query(DbGame)
        .filter(DbGame.id == str(game_id), DbGame.owner_id == user.id)
        .first()
    )
    if db_game is None:
        raise LookupError("Game not found")
    return db_game


def create_game(game_data: GameCreate, user: User) -> Game:
    db = _get_session()
    try:
        db_game = DbGame(
            owner_id=user.id,
            title=game_data.title,
            description=game_data.game_description,
            player_one=game_data.player_one_name,
            player_two=game_data.player_two_name,
            painted_one=game_data.player_one_battle_ready or False,
            painted_two=game_data.player_two_battle_ready or False,
            finished=game_data.game_finished,
        )
        db.add(db_game)
        db.commit()
        db.refresh(db_game)
        return orm_game_to_pydantic(db_game)
    finally:
        db.close()


def get_game(game_id: UUID, user: User) -> Game:
    db = _get_session()
    try:
        db_game = _get_owned_db_game(db, game_id, user)
        return orm_game_to_pydantic(db_game)
    finally:
        db.close()


def get_games(user: User) -> list[Game]:
    db = _get_session()
    try:
        db_games = db.query(DbGame).filter(DbGame.owner_id == user.id).all()
        return [orm_game_to_pydantic(g) for g in db_games]
    finally:
        db.close()


def update_game(game_id: UUID, game_data: GameUpdate, user: User) -> Game:
    db = _get_session()
    try:
        db_game = _get_owned_db_game(db, game_id, user)

        updates = game_data.model_dump(exclude_unset=True)
        field_map = {
            "title": "title",
            "game_description": "description",
            "player_one_name": "player_one",
            "player_two_name": "player_two",
            "player_one_battle_ready": "painted_one",
            "player_two_battle_ready": "painted_two",
            "game_finished": "finished",
        }
        for key, value in updates.items():
            if key in field_map:
                setattr(db_game, field_map[key], value)

        db.commit()
        db.refresh(db_game)
        return orm_game_to_pydantic(db_game)
    finally:
        db.close()


def delete_game(game_id: UUID, user: User) -> None:
    db = _get_session()
    try:
        db_game = _get_owned_db_game(db, game_id, user)
        db.delete(db_game)
        db.commit()
    finally:
        db.close()
