from fastapi import FastAPI

from app.routers.health import router as health_router
from app.routers.categories import router as categories_router
from app.routers.products import router as products_router
from app.routers.batches import router as batches_router
from app.routers.customers import router as customers_router
from app.routers.orders import router as orders_router
from app.routers.movements import router as movements_router

from app.routers.inventory import router as inventory_router
from app.routers.reports import router as reports_router

app = FastAPI(title="Nutri Store API", version="0.3.0")

app.include_router(health_router)
app.include_router(categories_router)
app.include_router(products_router)
app.include_router(batches_router)
app.include_router(customers_router)
app.include_router(orders_router)
app.include_router(movements_router)

app.include_router(inventory_router)
app.include_router(reports_router)
