from __future__ import annotations

import uuid
from typing import Dict, List, Optional

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.restaurant import DiningOffer, Restaurant, RestaurantPlatformListing


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _effective_discount_pct(offer: DiningOffer) -> int:
    """Return the best integer discount percentage for sorting purposes."""
    if offer.discount_percentage is not None:
        return offer.discount_percentage
    # For flat-value offers we cannot easily compare without order value,
    # so treat them as 0 for percentage-based ranking.
    return 0


# ---------------------------------------------------------------------------
# Public service functions
# ---------------------------------------------------------------------------


def mark_best_deals(db: Session, listing_id: uuid.UUID) -> None:
    """
    Among all active offers for a given listing, mark is_best_deal=True on
    the offer with the highest discount_percentage (or highest discount_value
    as fallback).  All other offers are marked False.
    """
    stmt = (
        select(DiningOffer)
        .where(DiningOffer.listing_id == listing_id, DiningOffer.is_active.is_(True))
    )
    offers: List[DiningOffer] = db.execute(stmt).scalars().all()

    if not offers:
        return

    # Reset all
    for offer in offers:
        offer.is_best_deal = False

    # Find best by percentage first, then by flat value
    best = max(
        offers,
        key=lambda o: (
            o.discount_percentage if o.discount_percentage is not None else 0,
            o.discount_value if o.discount_value is not None else 0.0,
        ),
    )
    best.is_best_deal = True
    db.flush()


def calculate_best_offer_for_restaurant(restaurant: Restaurant) -> Dict:
    """
    Across all platform listings, find the single best discount offer.
    Returns a dict with keys: discount_percentage, discount_value, platform_slug, platform_name, offer_title.
    """
    best_pct: Optional[int] = None
    best_value: Optional[float] = None
    best_platform_slug: Optional[str] = None
    best_platform_name: Optional[str] = None
    best_title: Optional[str] = None

    for listing in restaurant.platform_listings:
        if not listing.is_active:
            continue
        platform_slug = listing.platform.slug if listing.platform else ""
        platform_name = listing.platform.name if listing.platform else ""
        for offer in listing.offers:
            if not offer.is_active:
                continue
            pct = offer.discount_percentage or 0
            val = offer.discount_value or 0.0

            current_best_pct = best_pct or 0
            current_best_val = best_value or 0.0

            if pct > current_best_pct or (pct == current_best_pct and val > current_best_val):
                best_pct = offer.discount_percentage
                best_value = offer.discount_value
                best_platform_slug = platform_slug
                best_platform_name = platform_name
                best_title = offer.offer_title

    return {
        "discount_percentage": best_pct,
        "discount_value": best_value,
        "platform_slug": best_platform_slug,
        "platform_name": best_platform_name,
        "offer_title": best_title,
    }


def get_offer_summary_by_platform(restaurant: Restaurant) -> Dict[str, Dict]:
    """
    Build a summary dict keyed by platform slug:
      {
        "swiggy": {
            "platform_id": 1,
            "platform_name": "Swiggy Dineout",
            "best_pct": 20,
            "best_value": None,
            "offer_count": 2,
            "offers": [...],
        },
        ...
      }
    """
    summary: Dict[str, Dict] = {}

    for listing in restaurant.platform_listings:
        if not listing.is_active or not listing.platform:
            continue
        slug = listing.platform.slug
        active_offers = [o for o in listing.offers if o.is_active]

        best_pct = max(
            (o.discount_percentage for o in active_offers if o.discount_percentage is not None),
            default=None,
        )
        best_value = max(
            (o.discount_value for o in active_offers if o.discount_value is not None),
            default=None,
        )

        summary[slug] = {
            "platform_id": listing.platform_id,
            "platform_name": listing.platform.name,
            "platform_slug": slug,
            "platform_color": listing.platform.color,
            "best_pct": best_pct,
            "best_value": best_value,
            "offer_count": len(active_offers),
            "offers": active_offers,
        }

    return summary
