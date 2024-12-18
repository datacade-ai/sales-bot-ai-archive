import fastapi
from database import init_db
from contextlib import asynccontextmanager
from api.api_router import router as api_router
from sentry import init_sentry
from api.v2.sqs.main import main as sqs_main
import asyncio

init_sentry()

@asynccontextmanager
async def lifespan(app: fastapi.FastAPI):
    await init_db()
    print("DB initialized")
    asyncio.create_task(sqs_main())
    yield

app = fastapi.FastAPI(lifespan=lifespan)

app.include_router(api_router, prefix="/api")

@app.get("/")
def read_root():
    return {"message": "HELLO FROM ROOT"}

@app.get("/sentry-debug")
async def trigger_error():
    1 / 0