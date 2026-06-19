from fastapi import APIRouter

from app.api.clicks.router import router as clicks_router
from app.api.payments.router import router as payments_router


router = APIRouter()

routers_to_include = [
    clicks_router,
    payments_router,
]

for router_to_include in routers_to_include:
    router.include_router(router_to_include)
