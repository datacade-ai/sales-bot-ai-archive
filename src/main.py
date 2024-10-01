import fastapi
from database import init_db
from contextlib import asynccontextmanager
from api.api_router import router as api_router

@asynccontextmanager
async def lifespan(app: fastapi.FastAPI):
    await init_db()
    yield

app = fastapi.FastAPI(lifespan=lifespan)

app.include_router(api_router, prefix="/api")

@app.get("/")
def read_root():
    return {"message": "HELLO FROM ROOT"}
