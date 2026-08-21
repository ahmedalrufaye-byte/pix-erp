from fastapi import APIRouter

from app.api.v1.endpoints import (
    auth,
    users,
    branches,
    products,
    dashboard,
    inventory,
    sales,
    accounting,
    reports,
    categories,
    purchases,
    cashbox,
    transfers,
    audit,
    approvals,
    quotes,
    roles,
    customers,
    expenses,
    hr,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(users.router)
api_router.include_router(branches.router)
api_router.include_router(products.router)
api_router.include_router(categories.router)
api_router.include_router(dashboard.router)
api_router.include_router(inventory.router)
api_router.include_router(sales.router)
api_router.include_router(accounting.router)
api_router.include_router(reports.router)
api_router.include_router(purchases.router)
api_router.include_router(cashbox.router)
api_router.include_router(transfers.router)
api_router.include_router(audit.router)
api_router.include_router(audit.notifications_router)
api_router.include_router(approvals.router)
api_router.include_router(quotes.router)
api_router.include_router(roles.router)
api_router.include_router(customers.router)
api_router.include_router(expenses.router)
api_router.include_router(hr.router)
