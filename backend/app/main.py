from __future__ import annotations

from contextlib import asynccontextmanager
from typing import AsyncGenerator

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import admin, filters, offers, restaurants
from app.config import settings
from app.database import SessionLocal, create_tables


# ---------------------------------------------------------------------------
# Startup helpers
# ---------------------------------------------------------------------------


def _seed_platforms_if_empty() -> None:
    """Ensure the three core platforms exist in the database."""
    from sqlalchemy import select

    from app.models.restaurant import Platform

    db = SessionLocal()
    try:
        count = db.execute(select(Platform)).scalars().first()
        if count is None:
            from datetime import datetime, timezone

            platforms = [
                Platform(
                    name="Swiggy Dineout",
                    slug="swiggy",
                    base_url="https://www.swiggy.com/dineout",
                    logo_url=None,
                    color="#FF5722",
                ),
                Platform(
                    name="Zomato Dining",
                    slug="zomato",
                    base_url="https://www.zomato.com",
                    logo_url=None,
                    color="#E23744",
                ),
                Platform(
                    name="EazyDiner",
                    slug="eazydiner",
                    base_url="https://www.eazydiner.com",
                    logo_url=None,
                    color="#00897B",
                ),
            ]
            db.add_all(platforms)
            db.commit()
    finally:
        db.close()


# ---------------------------------------------------------------------------
# Lifespan
# ---------------------------------------------------------------------------


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    # Startup
    create_tables()
    _seed_platforms_if_empty()
    yield
    # Shutdown (nothing to clean up for sync SQLAlchemy)


# ---------------------------------------------------------------------------
# App factory
# ---------------------------------------------------------------------------


app = FastAPI(
    title="Deaall - Dining Discount Comparison API",
    description="Compare dining discounts across Swiggy Dineout, Zomato Dining and EazyDiner.",
    version="1.0.0",
    lifespan=lifespan,
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Routers
app.include_router(restaurants.router)
app.include_router(filters.router)
app.include_router(offers.router)
app.include_router(admin.router)


# ---------------------------------------------------------------------------
# Health check
# ---------------------------------------------------------------------------


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok", "service": "deaall-backend"}
