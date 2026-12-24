from fastapi import APIRouter

from app.api.v1.endpoints import auth, health, inventory, orders, suppliers

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(inventory.router)
api_router.include_router(suppliers.router)
api_router.include_router(orders.router)
