from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from src.api.routes import router
from src.config import settings
from src.database import Base, engine
from src import models  # noqa: F401  (register tables)


@asynccontextmanager
async def lifespan(_: FastAPI):
    # Safe if database/schema.sql was already applied: existing tables are left untouched.
    Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(title="Exness Discipline Tracker API", version="1.0.0", lifespan=lifespan)

origins = settings.cors_origin_list or ["*"]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)
app.include_router(router)


@app.get("/health")
def health() -> dict:
    return {"status": "ok"}
