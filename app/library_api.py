from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from langgraph.checkpoint.postgres import PostgresSaver
from psycopg.rows import dict_row
from psycopg_pool import ConnectionPool
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.agent.agent import build_agent
from app.config.config import checkpoint_db_uri
from app.core.database import get_db
from app.core.jwt_security import secret_key
from app.router.auth_router import router as auth_router
from app.router.conversation_router import router as conversation_router


@asynccontextmanager
async def lifespan(app: FastAPI):
    secret_key()
    with ConnectionPool(
        conninfo=checkpoint_db_uri(),
        min_size=1,
        max_size=8,
        kwargs={"autocommit": True, "prepare_threshold": 0, "row_factory": dict_row},
        open=False,
    ) as pool:
        pool.wait(timeout=10)
        app.state.library_agent = build_agent(PostgresSaver(pool))
        yield


app = FastAPI(
    title="Agentic Library API",
    description="Library catalog assistant with persistent chat and explicit loan approval.",
    version="1.0.0",
    lifespan=lifespan,
)
app.include_router(auth_router)
app.include_router(conversation_router)


@app.get("/health", tags=["Health"])
def health():
    try:
        with get_db() as db:
            db.execute(text("SELECT 1"))
    except SQLAlchemyError as ex:
        raise HTTPException(status_code=503, detail="Database unavailable.") from ex
    return {"status": "ok"}
