from uuid import UUID

from sqlalchemy.orm import Session

from converters import orm_round_to_pydantic
from database import SessionLocal
from db_models import Game as DbGame
from db_models import Round as DbRound
from db_models import RoundImage as DbRoundImage
from db_models import User
from models import (
    MAX_ROUNDS,
    MAX_TOTAL_SCORE,
    Round,
    RoundCreate,
    RoundImage,
    RoundUpdate,
)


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


def _get_db_round(db: Session, game_id: UUID, round_id: UUID) -> DbRound:
    db_round = (
        db.query(DbRound)
        .filter(DbRound.game_id == str(game_id), DbRound.id == str(round_id))
        .first()
    )
    if db_round is None:
        raise LookupError("Round not found")
    return db_round


def validate_total_scores(rounds: list[Round]) -> None:
    score_fields = (
        "primary_score_player_one",
        "primary_score_player_two",
        "secondary_score_player_one",
        "secondary_score_player_two",
    )
    for field in score_fields:
        total = sum(getattr(round_item, field) for round_item in rounds)
        if total > MAX_TOTAL_SCORE:
            raise ValueError(
                f"{field} cannot exceed {MAX_TOTAL_SCORE} across all rounds"
            )


def create_round(round_data: RoundCreate, game_id: UUID, user: User) -> Round:
    db = _get_session()
    try:
        db_game = _get_owned_db_game(db, game_id, user)
        if len(db_game.rounds) >= MAX_ROUNDS:
            raise ValueError(f"A game cannot have more than {MAX_ROUNDS} rounds")

        db_round = DbRound(
            game_id=str(game_id),
            number=len(db_game.rounds) + 1,
            description=round_data.round_description,
            primary_score_player_one=round_data.primary_score_player_one,
            primary_score_player_two=round_data.primary_score_player_two,
            secondary_score_player_one=round_data.secondary_score_player_one,
            secondary_score_player_two=round_data.secondary_score_player_two,
        )
        for img in round_data.images:
            db_round.images.append(
                DbRoundImage(
                    image=img.image,
                    image_description=img.image_description,
                    mimetype=img.mimetype,
                    x_dim=img.x_dim,
                    y_dim=img.y_dim,
                )
            )

        db.add(db_round)
        db.flush()

        existing = [orm_round_to_pydantic(r) for r in db_game.rounds]
        new_round_pydantic = orm_round_to_pydantic(db_round)
        validate_total_scores([*existing, new_round_pydantic])

        db.commit()
        db.refresh(db_round)
        return orm_round_to_pydantic(db_round)
    finally:
        db.close()


def get_round(game_id: UUID, round_id: UUID, user: User) -> Round:
    db = _get_session()
    try:
        _get_owned_db_game(db, game_id, user)
        db_round = _get_db_round(db, game_id, round_id)
        return orm_round_to_pydantic(db_round)
    finally:
        db.close()


def update_round(game_id: UUID, round_id: UUID, round_data: RoundUpdate, user: User) -> Round:
    db = _get_session()
    try:
        db_game = _get_owned_db_game(db, game_id, user)
        db_round = _get_db_round(db, game_id, round_id)

        updates = round_data.model_dump(exclude_unset=True)
        field_map = {
            "round_description": "description",
            "primary_score_player_one": "primary_score_player_one",
            "primary_score_player_two": "primary_score_player_two",
            "secondary_score_player_one": "secondary_score_player_one",
            "secondary_score_player_two": "secondary_score_player_two",
        }
        for key, value in updates.items():
            if key in field_map:
                setattr(db_round, field_map[key], value)

        db.flush()
        all_rounds = [orm_round_to_pydantic(r) for r in db_game.rounds]
        validate_total_scores(all_rounds)

        db.commit()
        db.refresh(db_round)
        return orm_round_to_pydantic(db_round)
    finally:
        db.close()


def delete_round(game_id: UUID, round_id: UUID, user: User) -> None:
    db = _get_session()
    try:
        _get_owned_db_game(db, game_id, user)
        db_round = _get_db_round(db, game_id, round_id)
        db.delete(db_round)
        db.commit()
    finally:
        db.close()


def create_round_image(game_id: UUID, round_id: UUID, image_data: RoundImage, user: User) -> RoundImage:
    db = _get_session()
    try:
        from converters import orm_image_to_pydantic

        _get_owned_db_game(db, game_id, user)
        _get_db_round(db, game_id, round_id)
        db_image = DbRoundImage(
            round_id=str(round_id),
            image=image_data.image,
            image_description=image_data.image_description,
            mimetype=image_data.mimetype,
            x_dim=image_data.x_dim,
            y_dim=image_data.y_dim,
        )
        db.add(db_image)
        db.commit()
        db.refresh(db_image)
        return orm_image_to_pydantic(db_image)
    finally:
        db.close()


def update_round_image(game_id: UUID, round_id: UUID, image_id: UUID, image_data: RoundImage, user: User) -> RoundImage:
    db = _get_session()
    try:
        from converters import orm_image_to_pydantic

        _get_owned_db_game(db, game_id, user)
        db_image = (
            db.query(DbRoundImage)
            .filter(
                DbRoundImage.round_id == str(round_id),
                DbRoundImage.id == str(image_id),
            )
            .first()
        )
        if db_image is None:
            raise LookupError("Image not found")

        updates = image_data.model_dump(exclude_unset=True)
        field_map = {
            "image": "image",
            "image_description": "image_description",
            "mimetype": "mimetype",
            "x_dim": "x_dim",
            "y_dim": "y_dim",
        }
        for key, value in updates.items():
            if key in field_map:
                setattr(db_image, field_map[key], value)

        db.commit()
        db.refresh(db_image)
        return orm_image_to_pydantic(db_image)
    finally:
        db.close()


def delete_round_image(game_id: UUID, round_id: UUID, image_id: UUID, user: User) -> None:
    db = _get_session()
    try:
        _get_owned_db_game(db, game_id, user)
        db_image = (
            db.query(DbRoundImage)
            .filter(
                DbRoundImage.round_id == str(round_id),
                DbRoundImage.id == str(image_id),
            )
            .first()
        )
        if db_image is None:
            raise LookupError("Image not found")
        db.delete(db_image)
        db.commit()
    finally:
        db.close()
