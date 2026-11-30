"""Database-backed game storage. Replaces the former in-memory list."""
from sqlalchemy.orm import Session

from database import SessionLocal
from db_models import Game as DbGame


def get_session() -> Session:
    return SessionLocal()


def get_all_db_games(db: Session) -> list[DbGame]:
    return db.query(DbGame).all()
