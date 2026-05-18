from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from geoalchemy2 import Geometry
from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    func,
)
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.database import Base


class Platform(Base):
    __tablename__ = "platforms"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    slug: Mapped[str] = mapped_column(String(50), unique=True, nullable=False)
    base_url: Mapped[str] = mapped_column(String(255), nullable=False, default="")
    logo_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    color: Mapped[str] = mapped_column(String(20), nullable=False, default="#000000")
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    # relationships
    listings: Mapped[List["RestaurantPlatformListing"]] = relationship(
        "RestaurantPlatformListing", back_populates="platform"
    )
    scrape_runs: Mapped[List["ScrapeRun"]] = relationship(
        "ScrapeRun", back_populates="platform"
    )


class Restaurant(Base):
    __tablename__ = "restaurants"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    normalized_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    locality: Mapped[str] = mapped_column(String(100), nullable=False, default="")
    city: Mapped[str] = mapped_column(String(100), nullable=False, default="Bengaluru")
    address: Mapped[str] = mapped_column(Text, nullable=False, default="")
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    location: Mapped[Optional[object]] = mapped_column(
        Geometry(geometry_type="POINT", srid=4326), nullable=True
    )
    cuisine: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    avg_rating: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    primary_image_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # relationships
    platform_listings: Mapped[List["RestaurantPlatformListing"]] = relationship(
        "RestaurantPlatformListing", back_populates="restaurant", cascade="all, delete-orphan"
    )


class RestaurantPlatformListing(Base):
    __tablename__ = "restaurant_platform_listings"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    restaurant_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("restaurants.id", ondelete="CASCADE"), nullable=False, index=True
    )
    platform_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("platforms.id", ondelete="RESTRICT"), nullable=False, index=True
    )
    platform_restaurant_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    platform_name: Mapped[str] = mapped_column(String(255), nullable=False)
    platform_address: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    platform_locality: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    latitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    longitude: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    cuisine: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    rating: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    review_count: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    source_url: Mapped[Optional[str]] = mapped_column(String(500), nullable=True)
    last_scraped_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    # relationships
    restaurant: Mapped["Restaurant"] = relationship(
        "Restaurant", back_populates="platform_listings"
    )
    platform: Mapped["Platform"] = relationship("Platform", back_populates="listings")
    offers: Mapped[List["DiningOffer"]] = relationship(
        "DiningOffer", back_populates="listing", cascade="all, delete-orphan"
    )


class DiningOffer(Base):
    __tablename__ = "dining_offers"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    listing_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True),
        ForeignKey("restaurant_platform_listings.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    offer_title: Mapped[str] = mapped_column(String(500), nullable=False)
    discount_percentage: Mapped[Optional[int]] = mapped_column(Integer, nullable=True)
    discount_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    max_discount: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    min_order_value: Mapped[Optional[float]] = mapped_column(Float, nullable=True)
    terms: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    valid_days: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    valid_times: Mapped[Optional[str]] = mapped_column(String(100), nullable=True)
    is_best_deal: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )

    # relationships
    listing: Mapped["RestaurantPlatformListing"] = relationship(
        "RestaurantPlatformListing", back_populates="offers"
    )


class ScrapeRun(Base):
    __tablename__ = "scrape_runs"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    platform_id: Mapped[Optional[int]] = mapped_column(
        Integer, ForeignKey("platforms.id", ondelete="SET NULL"), nullable=True
    )
    apify_run_id: Mapped[Optional[str]] = mapped_column(String(255), nullable=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="started")
    records_scraped: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_inserted: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    records_updated: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    error_message: Mapped[Optional[str]] = mapped_column(Text, nullable=True)
    started_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    completed_at: Mapped[Optional[datetime]] = mapped_column(
        DateTime(timezone=True), nullable=True
    )

    # relationships
    platform: Mapped[Optional["Platform"]] = relationship(
        "Platform", back_populates="scrape_runs"
    )
