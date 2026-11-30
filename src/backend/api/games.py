from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import Response
from uuid import UUID

from db_models import User
from models import Game, GameCreate, GameUpdate
from services.auth_service import get_current_user
from services.game_service import (
    create_game as create_game_service,
    get_game as get_game_service,
    get_games as get_games_service,
    update_game as update_game_service,
    delete_game as delete_game_service,
)
from services.game_transfer import (
    export_games as export_games_service,
    import_games as import_games_service,
)

router = APIRouter(prefix="/games", tags=["games"])


@router.get("/", response_model=list[Game])
async def get_games(user: User = Depends(get_current_user)) -> list[Game]:
    return get_games_service(user)


@router.get("/export", response_class=Response)
async def export_games(user: User = Depends(get_current_user)) -> Response:
    games = get_games_service(user)
    content = export_games_service(games)

    return Response(
        content=content,
        media_type="application/json",
        headers={
            "Content-Disposition": 'attachment; filename="export.json"',
        },
    )


@router.post("/import", response_model=list[Game], status_code=status.HTTP_201_CREATED)
async def import_games(games_data: list[Game], user: User = Depends(get_current_user)) -> list[Game]:
    try:
        return import_games_service(games_data, user)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail=str(error),
        ) from error


@router.get("/{game_id}", response_model=Game)
async def get_game(game_id: UUID, user: User = Depends(get_current_user)) -> Game:
    try:
        return get_game_service(game_id, user)
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error


@router.post("/", response_model=Game, status_code=status.HTTP_201_CREATED)
async def create_game(game_data: GameCreate, user: User = Depends(get_current_user)) -> Game:
    return create_game_service(game_data, user)


@router.patch("/{game_id}", response_model=Game)
async def update_game(game_id: UUID, game_data: GameUpdate, user: User = Depends(get_current_user)) -> Game:
    try:
        return update_game_service(game_id, game_data, user)
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error


@router.delete("/{game_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_game(game_id: UUID, user: User = Depends(get_current_user)) -> None:
    try:
        delete_game_service(game_id, user)
    except LookupError as error:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(error),
        ) from error
