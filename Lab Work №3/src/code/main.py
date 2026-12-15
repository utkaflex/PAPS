from contextlib import asynccontextmanager
from fastapi import FastAPI
from src.database import Base, engine, SessionLocal
from src.scheduling.router import router
from src.seed import seed

@asynccontextmanager
async def lifespan(app):
    Base.metadata.create_all(engine)
    with SessionLocal() as db:
        seed(db)
    yield

app = FastAPI(title="Lab 3: Назначение рейса", lifespan=lifespan)
app.include_router(router)
