from fastapi import APIRouter
from src.api.v1 import api as v1_api
from src.api.v2 import api as v2_api
router = APIRouter()

router.include_router(v1_api.router, prefix="/v1")
router.include_router(v2_api.router, prefix="/v2")
