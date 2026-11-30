from datetime import datetime, timezone
from uuid import UUID, uuid4

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from database import Base


def _uuid_str() -> str:
    return str(uuid4())


def _now() -> datetime:
    return datetime.now(timezone.utc)


class User(Base):
    __tablename__ = "user"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    username: Mapped[str] = mapped_column(String(50), unique=True, index=True)
    password_hash: Mapped[str] = mapped_column(String(255))
    created_at: Mapped[datetime] = mapped_column(default=_now)

    games: Mapped[list["Game"]] = relationship(back_populates="owner")


class Game(Base):
    __tablename__ = "game"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    owner_id: Mapped[str | None] = mapped_column(String(36), ForeignKey("user.id"), default=None)
    title: Mapped[str] = mapped_column(String(255))
    description: Mapped[str | None] = mapped_column(Text, default=None)
    player_one: Mapped[str | None] = mapped_column(String(255), default=None)
    player_two: Mapped[str | None] = mapped_column(String(255), default=None)
    painted_one: Mapped[bool] = mapped_column(default=False)
    painted_two: Mapped[bool] = mapped_column(default=False)
    finished: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(default=_now)

    owner: Mapped[User] = relationship(back_populates="games")
    rounds: Mapped[list["Round"]] = relationship(
        back_populates="game", cascade="all, delete-orphan", order_by="Round.number"
    )


class Round(Base):
    __tablename__ = "round"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    game_id: Mapped[str] = mapped_column(String(36), ForeignKey("game.id"))
    number: Mapped[int] = mapped_column(default=1)
    description: Mapped[str | None] = mapped_column(Text, default=None)
    primary_score_player_one: Mapped[int] = mapped_column(default=0)
    primary_score_player_two: Mapped[int] = mapped_column(default=0)
    secondary_score_player_one: Mapped[int] = mapped_column(default=0)
    secondary_score_player_two: Mapped[int] = mapped_column(default=0)
    created_at: Mapped[datetime] = mapped_column(default=_now)

    game: Mapped[Game] = relationship(back_populates="rounds")
    images: Mapped[list["RoundImage"]] = relationship(
        back_populates="round", cascade="all, delete-orphan"
    )


class RoundImage(Base):
    __tablename__ = "photo"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid_str)
    round_id: Mapped[str] = mapped_column(String(36), ForeignKey("round.id"))
    image: Mapped[str] = mapped_column(Text)
    image_description: Mapped[str | None] = mapped_column(Text, default=None)
    mimetype: Mapped[str] = mapped_column(String(100))
    x_dim: Mapped[int] = mapped_column(default=0)
    y_dim: Mapped[int] = mapped_column(default=0)

    round: Mapped[Round] = relationship(back_populates="images")
