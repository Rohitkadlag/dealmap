from __future__ import annotations

import re
import uuid
from typing import Optional

from fuzzywuzzy import fuzz
from haversine import Unit, haversine
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.models.restaurant import Restaurant

# ---------------------------------------------------------------------------
# Text normalisation helpers
# ---------------------------------------------------------------------------

_COMMON_REPLACEMENTS = {
    "&": "and",
    "restro": "restaurant",
    "resto": "restaurant",
    "barbeque": "bbq",
    "bar-b-q": "bbq",
    "bar b q": "bbq",
    "brew pub": "brewpub",
    "brew-pub": "brewpub",
    "cafe": "cafe",
    "café": "cafe",
}

_PUNCT_RE = re.compile(r"[^\w\s]")
_MULTI_SPACE_RE = re.compile(r"\s+")


def normalize_name(name: str) -> str:
    """Return a normalised lowercase string suitable for fuzzy matching."""
    text = name.lower().strip()
    # Apply common replacements before stripping punctuation
    for src, dst in _COMMON_REPLACEMENTS.items():
        text = text.replace(src, dst)
    # Remove punctuation
    text = _PUNCT_RE.sub(" ", text)
    # Collapse whitespace
    text = _MULTI_SPACE_RE.sub(" ", text).strip()
    return text


# ---------------------------------------------------------------------------
# Similarity / distance calculations
# ---------------------------------------------------------------------------


def calculate_name_similarity(a: str, b: str) -> float:
    """Return name similarity score between 0 and 1 using token_sort_ratio."""
    norm_a = normalize_name(a)
    norm_b = normalize_name(b)
    ratio = fuzz.token_sort_ratio(norm_a, norm_b)
    return ratio / 100.0


def calculate_distance_km(
    lat1: float, lng1: float, lat2: float, lng2: float
) -> float:
    """Return great-circle distance in kilometres using haversine formula."""
    return haversine((lat1, lng1), (lat2, lng2), unit=Unit.KILOMETERS)


# ---------------------------------------------------------------------------
# Matching logic
# ---------------------------------------------------------------------------


def _score_candidate(
    candidate: Restaurant,
    name: str,
    locality: str,
    lat: Optional[float],
    lng: Optional[float],
) -> float:
    """Composite score: 0.6 name + 0.2 locality + 0.2 distance."""
    name_sim = calculate_name_similarity(name, candidate.name)

    locality_sim = 0.0
    if locality and candidate.locality:
        locality_sim = calculate_name_similarity(locality, candidate.locality)

    distance_score = 0.0
    if (
        lat is not None
        and lng is not None
        and candidate.latitude is not None
        and candidate.longitude is not None
    ):
        dist_km = calculate_distance_km(lat, lng, candidate.latitude, candidate.longitude)
        distance_score = 1.0 if dist_km < 0.2 else 0.0

    return 0.6 * name_sim + 0.2 * locality_sim + 0.2 * distance_score


def find_matching_restaurant(
    db: Session,
    name: str,
    address: str,
    locality: str,
    lat: Optional[float],
    lng: Optional[float],
) -> Optional[Restaurant]:
    """
    Query existing restaurants in the same locality and return the best
    candidate if its composite score exceeds 0.75; otherwise return None.
    """
    # Narrow candidates by locality (case-insensitive) or nearby area
    stmt = select(Restaurant)
    if locality:
        stmt = stmt.where(
            func.lower(Restaurant.locality) == func.lower(locality)
        )
    candidates = db.execute(stmt).scalars().all()

    best_match: Optional[Restaurant] = None
    best_score = 0.0

    for candidate in candidates:
        score = _score_candidate(candidate, name, locality, lat, lng)
        if score > best_score:
            best_score = score
            best_match = candidate

    if best_score >= 0.75:
        return best_match
    return None


# ---------------------------------------------------------------------------
# Get or create restaurant
# ---------------------------------------------------------------------------


def get_or_create_restaurant(db: Session, listing_data: dict) -> Restaurant:
    """
    Try to find an existing matching restaurant. If none is found, create a
    new one. Updates normalised name, rating and PostGIS location on match.
    """
    name: str = listing_data.get("name", "")
    address: str = listing_data.get("address", "")
    locality: str = listing_data.get("locality", "")
    lat: Optional[float] = listing_data.get("latitude")
    lng: Optional[float] = listing_data.get("longitude")
    cuisine: Optional[str] = listing_data.get("cuisine")
    rating: Optional[float] = listing_data.get("rating")
    image_url: Optional[str] = listing_data.get("primary_image_url")

    restaurant = find_matching_restaurant(db, name, address, locality, lat, lng)

    if restaurant is None:
        # Build PostGIS point if coordinates are available
        location = None
        if lat is not None and lng is not None:
            location = func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326)

        restaurant = Restaurant(
            id=uuid.uuid4(),
            name=name,
            normalized_name=normalize_name(name),
            locality=locality,
            city=listing_data.get("city", "Bengaluru"),
            address=address,
            latitude=lat,
            longitude=lng,
            location=location,
            cuisine=cuisine,
            avg_rating=rating,
            primary_image_url=image_url,
        )
        db.add(restaurant)
        db.flush()
    else:
        # Update mutable fields
        restaurant.normalized_name = normalize_name(name)
        if rating is not None:
            restaurant.avg_rating = rating
        if lat is not None and lng is not None:
            restaurant.latitude = lat
            restaurant.longitude = lng
            restaurant.location = func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326)
        if image_url and not restaurant.primary_image_url:
            restaurant.primary_image_url = image_url
        db.flush()

    return restaurant
