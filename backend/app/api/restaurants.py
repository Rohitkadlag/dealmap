from __future__ import annotations

import uuid
from typing import List, Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.database import get_db
from app.models.restaurant import (
    Restaurant,
    RestaurantPlatformListing,
)
from app.schemas.restaurant import (
    NearbyRestaurantsResponse,
    OfferOut,
    PlatformBase,
    PlatformOfferSummary,
    PlatformListingOut,
    RestaurantDetail,
    RestaurantNearbyItem,
)
from app.services.offer_service import calculate_best_offer_for_restaurant

router = APIRouter(prefix="/restaurants", tags=["restaurants"])


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _eager_load_opts():
    return (
        selectinload(Restaurant.platform_listings)
        .selectinload(RestaurantPlatformListing.offers),
        selectinload(Restaurant.platform_listings)
        .selectinload(RestaurantPlatformListing.platform),
    )


def _build_platform_summaries(restaurant: Restaurant) -> List[PlatformOfferSummary]:
    summaries: List[PlatformOfferSummary] = []
    for listing in restaurant.platform_listings:
        if not listing.is_active or not listing.platform:
            continue
        active_offers = [o for o in listing.offers if o.is_active]
        best_pct = max(
            (o.discount_percentage for o in active_offers if o.discount_percentage is not None),
            default=None,
        )
        best_val = max(
            (o.discount_value for o in active_offers if o.discount_value is not None),
            default=None,
        )
        summaries.append(
            PlatformOfferSummary(
                platform=PlatformBase.model_validate(listing.platform),
                best_discount_pct=best_pct,
                best_discount_value=best_val,
                offer_count=len(active_offers),
                offers=[OfferOut.model_validate(o) for o in active_offers],
                source_url=listing.source_url,
                rating=listing.rating,
            )
        )
    return summaries


def _build_nearby_item(
    restaurant: Restaurant, distance_km: Optional[float] = None
) -> RestaurantNearbyItem:
    best = calculate_best_offer_for_restaurant(restaurant)
    platform_summaries = _build_platform_summaries(restaurant)

    return RestaurantNearbyItem(
        id=restaurant.id,
        name=restaurant.name,
        locality=restaurant.locality,
        city=restaurant.city,
        address=restaurant.address,
        latitude=restaurant.latitude,
        longitude=restaurant.longitude,
        cuisine=restaurant.cuisine,
        avg_rating=restaurant.avg_rating,
        primary_image_url=restaurant.primary_image_url,
        distance_km=round(distance_km, 2) if distance_km is not None else None,
        best_discount_pct=best["discount_percentage"],
        best_discount_value=best["discount_value"],
        best_discount_platform=best["platform_slug"],
        platform_count=len([l for l in restaurant.platform_listings if l.is_active]),
        platform_summaries=platform_summaries,
    )


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.get("/nearby", response_model=NearbyRestaurantsResponse)
def get_nearby_restaurants(
    lat: float = Query(..., description="User latitude"),
    lng: float = Query(..., description="User longitude"),
    radius_km: float = Query(15.0, ge=0.5, le=50.0),
    locality: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
):
    """Return restaurants within radius_km of (lat, lng), optionally filtered by locality."""
    radius_meters = radius_km * 1000

    distance_expr = func.ST_Distance(
        func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326),
        Restaurant.location,
        True,  # use_spheroid -> meters
    ).label("distance_m")

    stmt = (
        select(Restaurant, distance_expr)
        .where(
            Restaurant.location.isnot(None),
            func.ST_DWithin(
                Restaurant.location,
                func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326),
                radius_meters,
                True,
            ),
        )
        .options(*_eager_load_opts())
        .order_by("distance_m")
    )

    if locality:
        stmt = stmt.where(func.lower(Restaurant.locality) == locality.lower())

    # Total count (before pagination)
    count_stmt = select(func.count()).select_from(stmt.subquery())
    total = db.execute(count_stmt).scalar_one()

    rows = db.execute(stmt.offset((page - 1) * limit).limit(limit)).all()

    items = []
    for row in rows:
        rest: Restaurant = row[0]
        dist_m: Optional[float] = row[1]
        items.append(_build_nearby_item(rest, dist_m / 1000.0 if dist_m is not None else None))

    return NearbyRestaurantsResponse(
        restaurants=items,
        total=total,
        page=page,
        limit=limit,
        radius_km=radius_km,
        lat=lat,
        lng=lng,
    )


@router.get("/search", response_model=List[RestaurantNearbyItem])
def search_restaurants(
    query: str = Query(..., min_length=1),
    lat: Optional[float] = Query(None),
    lng: Optional[float] = Query(None),
    db: Session = Depends(get_db),
):
    """Full-text search on restaurant name, locality, cuisine."""
    pattern = f"%{query.lower()}%"

    stmt = (
        select(Restaurant)
        .where(
            or_(
                func.lower(Restaurant.name).like(pattern),
                func.lower(Restaurant.locality).like(pattern),
                func.lower(Restaurant.cuisine).like(pattern),
            )
        )
        .options(*_eager_load_opts())
        .limit(50)
    )

    restaurants = db.execute(stmt).scalars().all()

    results = []
    for r in restaurants:
        distance_km: Optional[float] = None
        if lat is not None and lng is not None and r.latitude and r.longitude:
            from app.services.matching_service import calculate_distance_km
            distance_km = calculate_distance_km(lat, lng, r.latitude, r.longitude)
        results.append(_build_nearby_item(r, distance_km))

    if lat is not None and lng is not None:
        results.sort(key=lambda x: x.distance_km if x.distance_km is not None else 9999)

    return results


@router.get("/{restaurant_id}", response_model=RestaurantDetail)
def get_restaurant(
    restaurant_id: uuid.UUID,
    db: Session = Depends(get_db),
):
    """Return full restaurant detail with all platform listings and offers."""
    stmt = (
        select(Restaurant)
        .where(Restaurant.id == restaurant_id)
        .options(*_eager_load_opts())
    )
    restaurant = db.execute(stmt).scalars().first()

    if not restaurant:
        raise HTTPException(status_code=404, detail="Restaurant not found")

    best = calculate_best_offer_for_restaurant(restaurant)
    platform_summaries = _build_platform_summaries(restaurant)
    platform_listings = [PlatformListingOut.model_validate(l) for l in restaurant.platform_listings]

    return RestaurantDetail(
        id=restaurant.id,
        name=restaurant.name,
        locality=restaurant.locality,
        city=restaurant.city,
        address=restaurant.address,
        latitude=restaurant.latitude,
        longitude=restaurant.longitude,
        cuisine=restaurant.cuisine,
        avg_rating=restaurant.avg_rating,
        primary_image_url=restaurant.primary_image_url,
        created_at=restaurant.created_at,
        updated_at=restaurant.updated_at,
        platform_summaries=platform_summaries,
        platform_listings=platform_listings,
        best_discount_pct=best["discount_percentage"],
        best_discount_platform=best["platform_slug"],
        platform_count=len([l for l in restaurant.platform_listings if l.is_active]),
        distance_km=None,
    )
