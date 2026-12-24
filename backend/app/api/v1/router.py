from fastapi import APIRouter

from app.api.v1.endpoints import analytics, auth, employees, health, inventory, knowledge, orders, suppliers

api_router = APIRouter()
api_router.include_router(health.router)
api_router.include_router(auth.router)
api_router.include_router(inventory.router)
api_router.include_router(suppliers.router)
api_router.include_router(orders.router)
api_router.include_router(employees.router)
api_router.include_router(knowledge.router)
api_router.include_router(analytics.router)
