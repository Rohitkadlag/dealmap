from __future__ import annotations

import uuid
from datetime import datetime
from typing import List, Optional

from pydantic import BaseModel, ConfigDict


# ---------------------------------------------------------------------------
# Platform schemas
# ---------------------------------------------------------------------------


class PlatformBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    slug: str
    base_url: str
    logo_url: Optional[str] = None
    color: str


class PlatformOut(PlatformBase):
    created_at: datetime


# ---------------------------------------------------------------------------
# Offer schemas
# ---------------------------------------------------------------------------


class OfferOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    offer_title: str
    discount_percentage: Optional[int] = None
    discount_value: Optional[float] = None
    max_discount: Optional[float] = None
    min_order_value: Optional[float] = None
    terms: Optional[str] = None
    valid_days: Optional[str] = None
    valid_times: Optional[str] = None
    is_best_deal: bool
    is_active: bool
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Platform listing schema (full detail)
# ---------------------------------------------------------------------------


class PlatformListingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    platform_id: int
    platform: PlatformBase
    platform_name: str
    platform_address: Optional[str] = None
    platform_locality: Optional[str] = None
    cuisine: Optional[str] = None
    rating: Optional[float] = None
    review_count: Optional[int] = None
    source_url: Optional[str] = None
    last_scraped_at: Optional[datetime] = None
    is_active: bool
    offers: List[OfferOut] = []


# ---------------------------------------------------------------------------
# Platform offer summary (used in list + detail views)
# Nested platform object so the frontend can read platform.slug, platform.color
# ---------------------------------------------------------------------------


class PlatformOfferSummary(BaseModel):
    platform: PlatformBase
    best_discount_pct: Optional[int] = None
    best_discount_value: Optional[float] = None
    offer_count: int = 0
    offers: List[OfferOut] = []
    source_url: Optional[str] = None
    rating: Optional[float] = None


# ---------------------------------------------------------------------------
# Restaurant base (shared fields)
# ---------------------------------------------------------------------------


class RestaurantBase(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: uuid.UUID
    name: str
    locality: str
    city: str
    address: str
    latitude: Optional[float] = None
    longitude: Optional[float] = None
    cuisine: Optional[str] = None
    avg_rating: Optional[float] = None
    primary_image_url: Optional[str] = None


# ---------------------------------------------------------------------------
# Nearby list item
# ---------------------------------------------------------------------------


class RestaurantNearbyItem(RestaurantBase):
    distance_km: Optional[float] = None
    best_discount_pct: Optional[int] = None
    best_discount_value: Optional[float] = None
    best_discount_platform: Optional[str] = None
    platform_count: int = 0
    platform_summaries: List[PlatformOfferSummary] = []


# ---------------------------------------------------------------------------
# Full restaurant detail
# ---------------------------------------------------------------------------


class RestaurantDetail(RestaurantBase):
    created_at: datetime
    updated_at: datetime
    # Full offer comparison by platform
    platform_summaries: List[PlatformOfferSummary] = []
    # Full raw listings for any advanced use
    platform_listings: List[PlatformListingOut] = []
    # Convenience fields
    best_discount_pct: Optional[int] = None
    best_discount_platform: Optional[str] = None
    distance_km: Optional[float] = None
    platform_count: int = 0


# ---------------------------------------------------------------------------
# Response wrappers
# ---------------------------------------------------------------------------


class NearbyRestaurantsResponse(BaseModel):
    restaurants: List[RestaurantNearbyItem]
    total: int
    page: int
    limit: int
    radius_km: float
    lat: float
    lng: float


class AreaFilter(BaseModel):
    locality: str
    count: int
