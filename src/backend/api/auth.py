from fastapi import APIRouter, Depends, HTTPException, status

from db_models import User
from models_auth import TokenResponse, UserLogin, UserRegister, UserResponse
from services.auth_service import (
    authenticate_user,
    create_access_token,
    get_current_user,
    register_user,
)
from services.rate_limiter import rate_limit

router = APIRouter(prefix="/auth", tags=["auth"])


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
)
async def register(
    user_data: UserRegister,
    _: None = Depends(rate_limit(max_requests=5, window_seconds=60)),
) -> UserResponse:
    try:
        return register_user(user_data)
    except ValueError as error:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(error),
        ) from error


@router.post("/login", response_model=TokenResponse)
async def login(
    user_data: UserLogin,
    _: None = Depends(rate_limit(max_requests=5, window_seconds=60)),
) -> TokenResponse:
    if not authenticate_user(user_data):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid username or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    return TokenResponse(access_token=create_access_token(user_data.username))


@router.get("/me", response_model=UserResponse)
async def me(current_user: User = Depends(get_current_user)) -> UserResponse:
    return UserResponse(username=current_user.username)


@router.post("/logout", status_code=status.HTTP_204_NO_CONTENT)
async def logout(current_user: User = Depends(get_current_user)) -> None:
    # JWT is stateless; the client discards the token. This endpoint exists
    # so the frontend has a defined logout call and the token is validated.
    return None
