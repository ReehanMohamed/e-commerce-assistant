"""FastAPI application entrypoint for CommerceAssist."""

from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, assistant, auth, cart, inventory, orders, policies, products
from app.core.config import get_settings
from app.core.exceptions import register_exception_handlers
from app.core.logging import setup_logging
from app.database.session import client, close_database, create_indexes
from app.services.product_image_storage import migrate_legacy_product_images

settings = get_settings()
setup_logging(settings.DEBUG)


@asynccontextmanager
async def lifespan(_: FastAPI):
    client.admin.command("ping")
    create_indexes()
    migrate_legacy_product_images()
    try:
        yield
    finally:
        close_database()


app = FastAPI(
    title="CommerceAssist API",
    description="Multi-Agent E-Commerce Assistant Backend",
    version="1.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

register_exception_handlers(app)

app.include_router(auth.router)
app.include_router(products.router)
app.include_router(inventory.router)
app.include_router(cart.router)
app.include_router(orders.router)
app.include_router(policies.router)
app.include_router(assistant.router)
app.include_router(admin.router)


@app.get("/api/health", tags=["Health"])
def health_check() -> dict[str, str | bool]:
    return {
        "status": "ok",
        "app": settings.APP_NAME,
        "groq_configured": settings.groq_configured,
    }
