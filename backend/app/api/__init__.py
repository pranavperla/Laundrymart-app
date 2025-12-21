"""API routes initialization."""
from fastapi import APIRouter

from app.api.routes import auth, orders, customers, payments, settings, dashboard, webhooks, admin

api_router = APIRouter()

# Include all route modules
api_router.include_router(auth.router, prefix="/auth", tags=["Authentication"])
api_router.include_router(orders.router, prefix="/orders", tags=["Orders"])
api_router.include_router(customers.router, prefix="/customers", tags=["Customers"])
api_router.include_router(payments.router, prefix="/payments", tags=["Payments"])
api_router.include_router(settings.router, prefix="/settings", tags=["Settings"])
api_router.include_router(dashboard.router, prefix="/dashboard", tags=["Dashboard"])
api_router.include_router(webhooks.router, prefix="/webhooks", tags=["Webhooks"])
api_router.include_router(admin.router, prefix="/admin", tags=["Admin"])
