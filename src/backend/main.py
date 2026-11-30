import os

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.auth import router as auth_router
from api.games import router as games_router
from api.rounds import router as rounds_router
from database import init_db

app = FastAPI(root_path=os.getenv("APP_ROOT_PATH") or "")

app.add_middleware(CORSMiddleware, allow_origins=["*"], allow_methods=["*"], allow_headers=["*"])


@app.on_event("startup")
def on_startup() -> None:
    init_db()


app.include_router(games_router)
app.include_router(rounds_router)
app.include_router(auth_router)


@app.get("/health", include_in_schema=False)
def health() -> dict[str, str]:
    return {"status": "ok"}
