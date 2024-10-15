import fastapi
from database import init_db
from contextlib import asynccontextmanager
from api.api_router import router as api_router
from sentry import init_sentry

init_sentry()

@asynccontextmanager
async def lifespan(app: fastapi.FastAPI):
    await init_db()
    yield

app = fastapi.FastAPI(lifespan=lifespan)

app.include_router(api_router, prefix="/api")

@app.get("/")
def read_root():
    return {"message": "HELLO FROM ROOT"}

@app.get("/sentry-debug")
async def trigger_error():
    division_by_zero = 1 / 0