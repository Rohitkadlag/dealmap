from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any, Dict, List, Optional

import httpx
from fastapi import APIRouter, Depends, HTTPException, Header
from pydantic import BaseModel
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.models.restaurant import (
    DiningOffer,
    Platform,
    RestaurantPlatformListing,
    ScrapeRun,
)
from app.services.matching_service import get_or_create_restaurant
from app.services.offer_service import mark_best_deals

router = APIRouter(prefix="/admin", tags=["admin"])


# ---------------------------------------------------------------------------
# Source → platform slug mapping
# ---------------------------------------------------------------------------

SOURCE_TO_SLUG: Dict[str, str] = {
    "swiggy_dineout": "swiggy",
    "swiggy":         "swiggy",
    "zomato_dining":  "zomato",
    "zomato":         "zomato",
    "eazydiner":      "eazydiner",
}


# ---------------------------------------------------------------------------
# Request/response bodies
# ---------------------------------------------------------------------------


class SyncApifyRequest(BaseModel):
    """Manual sync: provide an Apify dataset/run ID and the platform slug."""
    apify_run_id: str
    platform_slug: str


class WebhookPayload(BaseModel):
    """
    Apify webhook payload sent when an Actor run finishes.
    Only the fields we need are mapped here.
    """
    actorId:   Optional[str] = None
    actorRunId: Optional[str] = None
    status:    Optional[str] = None
    # Apify embeds these in the top-level payload for convenience
    defaultDatasetId: Optional[str] = None
    # Allow extra fields from Apify without rejection
    model_config = {"extra": "allow"}


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _get_platform_or_404(db: Session, slug: str) -> Platform:
    p = db.execute(select(Platform).where(Platform.slug == slug)).scalars().first()
    if not p:
        raise HTTPException(status_code=404, detail=f"Platform '{slug}' not found")
    return p


def _resolve_platform_slug(item: Dict[str, Any], explicit_slug: Optional[str] = None) -> str:
    """
    Determine the platform slug from the item's 'source' field or the
    caller-provided explicit_slug.  Raises HTTPException if unresolvable.
    """
    if explicit_slug:
        return explicit_slug
    source = item.get("source", "")
    slug = SOURCE_TO_SLUG.get(source)
    if not slug:
        raise HTTPException(
            status_code=422,
            detail=f"Cannot determine platform from source='{source}'. "
                   "Pass platform_slug explicitly.",
        )
    return slug


def _upsert_listing(
    db: Session,
    restaurant_id: uuid.UUID,
    platform_id: int,
    item: Dict[str, Any],
) -> tuple[RestaurantPlatformListing, bool]:
    """Upsert a platform listing. Returns (listing, is_new)."""
    existing = db.execute(
        select(RestaurantPlatformListing).where(
            RestaurantPlatformListing.restaurant_id == restaurant_id,
            RestaurantPlatformListing.platform_id  == platform_id,
        )
    ).scalars().first()

    if existing:
        existing.platform_name     = item.get("name", existing.platform_name)
        existing.platform_address  = item.get("address",  existing.platform_address)
        existing.platform_locality = item.get("locality", existing.platform_locality)
        existing.rating            = item.get("rating",   existing.rating)
        existing.cuisine           = item.get("cuisine",  existing.cuisine)
        existing.source_url        = item.get("source_url", existing.source_url)
        existing.last_scraped_at   = datetime.now(timezone.utc)
        existing.is_active         = True
        db.flush()
        return existing, False

    listing = RestaurantPlatformListing(
        id=uuid.uuid4(),
        restaurant_id=restaurant_id,
        platform_id=platform_id,
        platform_restaurant_id=str(item.get("id", "")),
        platform_name=item.get("name", ""),
        platform_address=item.get("address"),
        platform_locality=item.get("locality"),
        latitude=item.get("latitude"),
        longitude=item.get("longitude"),
        cuisine=item.get("cuisine"),
        rating=item.get("rating"),
        source_url=item.get("source_url"),
        last_scraped_at=datetime.now(timezone.utc),
        is_active=True,
    )
    db.add(listing)
    db.flush()
    return listing, True


def _upsert_offer(
    db: Session,
    listing_id: uuid.UUID,
    offer_data: Dict[str, Any],
) -> DiningOffer:
    title = offer_data.get("offer_title", "")
    existing = db.execute(
        select(DiningOffer).where(
            DiningOffer.listing_id  == listing_id,
            DiningOffer.offer_title == title,
        )
    ).scalars().first()

    if existing:
        existing.discount_percentage = offer_data.get("discount_percentage", existing.discount_percentage)
        existing.discount_value      = offer_data.get("discount_value",      existing.discount_value)
        existing.max_discount        = offer_data.get("max_discount",        existing.max_discount)
        existing.min_order_value     = offer_data.get("min_order_value",     existing.min_order_value)
        existing.terms               = offer_data.get("terms",               existing.terms)
        existing.valid_days          = offer_data.get("valid_days",          existing.valid_days)
        existing.valid_times         = offer_data.get("valid_times",         existing.valid_times)
        existing.is_active           = True
        db.flush()
        return existing

    offer = DiningOffer(
        id=uuid.uuid4(),
        listing_id=listing_id,
        offer_title=title,
        discount_percentage=offer_data.get("discount_percentage"),
        discount_value=offer_data.get("discount_value"),
        max_discount=offer_data.get("max_discount"),
        min_order_value=offer_data.get("min_order_value"),
        terms=offer_data.get("terms"),
        valid_days=offer_data.get("valid_days", "Mon-Sun"),
        valid_times=offer_data.get("valid_times", "All day"),
        is_active=True,
    )
    db.add(offer)
    db.flush()
    return offer


def _normalize_item(raw: Dict[str, Any]) -> Dict[str, Any]:
    """
    Accept both 'name' and 'restaurant_name' from scrapers,
    normalise to 'name' so the rest of the pipeline is consistent.
    """
    item = dict(raw)
    if "restaurant_name" in item and "name" not in item:
        item["name"] = item.pop("restaurant_name")
    return item


def _process_items(
    db: Session,
    items: List[Dict[str, Any]],
    platform: Platform,
    run: ScrapeRun,
) -> tuple[int, int]:
    """
    Insert/update all items into the database.
    Returns (records_created, records_updated).
    """
    created = updated = 0

    for raw_item in items:
        item = _normalize_item(raw_item)
        if not item.get("name"):
            continue

        listing_data = {
            "name":              item["name"],
            "address":           item.get("address", ""),
            "locality":          item.get("locality", ""),
            "city":              item.get("city", "Bengaluru"),
            "latitude":          item.get("latitude"),
            "longitude":         item.get("longitude"),
            "cuisine":           item.get("cuisine"),
            "rating":            item.get("rating"),
            "primary_image_url": item.get("primary_image_url"),
        }

        restaurant = get_or_create_restaurant(db, listing_data)
        listing, is_new = _upsert_listing(db, restaurant.id, platform.id, item)

        if is_new:
            created += 1
        else:
            updated += 1

        for offer_data in item.get("offers", []):
            _upsert_offer(db, listing.id, offer_data)

        mark_best_deals(db, listing.id)
        run.records_scraped += 1

    return created, updated


def _fetch_apify_dataset(dataset_id: str) -> List[Dict[str, Any]]:
    """Fetch all items from an Apify dataset. Raises on HTTP error."""
    url = (
        f"https://api.apify.com/v2/datasets/{dataset_id}/items"
        f"?token={settings.APIFY_API_TOKEN}&format=json&clean=true"
    )
    with httpx.Client(timeout=120.0) as client:
        resp = client.get(url)
        resp.raise_for_status()
        return resp.json()


# ---------------------------------------------------------------------------
# Endpoints
# ---------------------------------------------------------------------------


@router.post("/scrape/sync-apify")
def sync_apify(body: SyncApifyRequest, db: Session = Depends(get_db)):
    """
    Manually sync a completed Apify run's dataset into the database.
    `apify_run_id` can be either a run ID or a dataset ID.
    """
    if not settings.APIFY_API_TOKEN:
        raise HTTPException(status_code=503, detail="APIFY_API_TOKEN is not configured")

    platform = _get_platform_or_404(db, body.platform_slug)

    run = ScrapeRun(
        id=uuid.uuid4(),
        platform_id=platform.id,
        apify_run_id=body.apify_run_id,
        status="started",
        started_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()

    try:
        items = _fetch_apify_dataset(body.apify_run_id)
    except Exception as exc:
        run.status = "failed"
        run.error_message = str(exc)
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        raise HTTPException(status_code=502, detail=f"Failed to fetch Apify dataset: {exc}")

    created, updated = _process_items(db, items, platform, run)

    run.status           = "completed"
    run.records_inserted = created
    run.records_updated  = updated
    run.completed_at     = datetime.now(timezone.utc)
    db.commit()

    return {
        "run_id":          str(run.id),
        "platform":        platform.slug,
        "records_scraped": run.records_scraped,
        "records_created": created,
        "records_updated": updated,
    }


@router.post("/scrape/webhook")
async def apify_webhook(
    payload: WebhookPayload,
    db: Session = Depends(get_db),
    x_apify_webhook_secret: Optional[str] = Header(None),
):
    """
    Apify webhook receiver — called automatically when an Actor run finishes.

    Configure this URL in your Apify Actor's webhook settings:
      POST https://your-backend-domain/admin/scrape/webhook
      Events: RUN_SUCCEEDED

    Apify sends the Actor run metadata including the defaultDatasetId.
    We resolve the platform from the Actor ID mapping stored in APIFY_ACTOR_ID
    env var (comma-separated list: swiggy:<id>,zomato:<id>,eazydiner:<id>)
    or fall back to inspecting the first dataset item's 'source' field.
    """
    if not settings.APIFY_API_TOKEN:
        raise HTTPException(status_code=503, detail="APIFY_API_TOKEN not configured")

    # Only process successful runs
    if payload.status not in (None, "SUCCEEDED"):
        return {"message": f"Ignoring run with status={payload.status}"}

    dataset_id = payload.defaultDatasetId or payload.actorRunId
    if not dataset_id:
        raise HTTPException(status_code=422, detail="Cannot determine dataset ID from webhook payload")

    # Fetch the dataset items
    try:
        items = _fetch_apify_dataset(dataset_id)
    except Exception as exc:
        raise HTTPException(status_code=502, detail=f"Failed to fetch dataset: {exc}")

    if not items:
        return {"message": "Dataset is empty — nothing to sync"}

    # Resolve platform from the first item's source field
    first_item = _normalize_item(items[0])
    source = first_item.get("source", "")
    platform_slug = SOURCE_TO_SLUG.get(source)

    # Fall back to APIFY_ACTOR_ID mapping: "swiggy:abc123,zomato:def456"
    if not platform_slug and payload.actorId and settings.APIFY_ACTOR_ID:
        mapping = {}
        for part in settings.APIFY_ACTOR_ID.split(","):
            part = part.strip()
            if ":" in part:
                slug, actor_id = part.split(":", 1)
                mapping[actor_id.strip()] = slug.strip()
        platform_slug = mapping.get(payload.actorId)

    if not platform_slug:
        raise HTTPException(
            status_code=422,
            detail=(
                f"Cannot resolve platform from source='{source}' or actorId='{payload.actorId}'. "
                "Set APIFY_ACTOR_ID=swiggy:<id>,zomato:<id>,eazydiner:<id>"
            ),
        )

    platform = _get_platform_or_404(db, platform_slug)

    run = ScrapeRun(
        id=uuid.uuid4(),
        platform_id=platform.id,
        apify_run_id=dataset_id,
        status="started",
        started_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()

    created, updated = _process_items(db, items, platform, run)

    run.status           = "completed"
    run.records_inserted = created
    run.records_updated  = updated
    run.completed_at     = datetime.now(timezone.utc)
    db.commit()

    return {
        "message":         "Webhook processed successfully",
        "platform":        platform_slug,
        "records_scraped": run.records_scraped,
        "records_created": created,
        "records_updated": updated,
    }


class IngestRequest(BaseModel):
    """Direct ingest from free scrapers — no Apify needed."""
    platform_slug: str
    items: List[Dict[str, Any]]


@router.post("/scrape/ingest")
def ingest_scrape_data(body: IngestRequest, db: Session = Depends(get_db)):
    """
    Ingest scraped items directly from any scraper (e.g. Playwright + OpenAI).
    Accepts { platform_slug, items: [...] } and runs the same upsert pipeline
    as the Apify webhook, without requiring Apify at all.
    """
    platform = _get_platform_or_404(db, body.platform_slug)

    run = ScrapeRun(
        id=uuid.uuid4(),
        platform_id=platform.id,
        apify_run_id=None,
        status="started",
        started_at=datetime.now(timezone.utc),
    )
    db.add(run)
    db.flush()

    try:
        created, updated = _process_items(db, body.items, platform, run)
    except Exception as exc:
        run.status = "failed"
        run.error_message = str(exc)
        run.completed_at = datetime.now(timezone.utc)
        db.commit()
        raise HTTPException(status_code=500, detail=f"Ingest failed: {exc}")

    run.status = "completed"
    run.records_inserted = created
    run.records_updated = updated
    run.completed_at = datetime.now(timezone.utc)
    db.commit()

    return {
        "run_id": str(run.id),
        "platform": platform.slug,
        "records_scraped": run.records_scraped,
        "records_created": created,
        "records_updated": updated,
    }


@router.post("/seed")
def seed_database(db: Session = Depends(get_db)):
    """Seed with mock data — only for local development when real scraping isn't available."""
    from seed_data import seed
    count = seed(db)
    return {"message": "Database seeded successfully", "count": count}


@router.get("/scrape/runs")
def list_scrape_runs(
    limit: int = 20,
    db: Session = Depends(get_db),
):
    """List recent scrape runs for monitoring."""
    from sqlalchemy import desc
    runs = db.execute(
        select(ScrapeRun).order_by(desc(ScrapeRun.started_at)).limit(limit)
    ).scalars().all()

    return [
        {
            "id":              str(r.id),
            "platform_id":     r.platform_id,
            "apify_run_id":    r.apify_run_id,
            "status":          r.status,
            "records_scraped": r.records_scraped,
            "records_created": r.records_inserted,
            "records_updated": r.records_updated,
            "error":           r.error_message,
            "started_at":      r.started_at.isoformat() if r.started_at else None,
            "completed_at":    r.completed_at.isoformat() if r.completed_at else None,
        }
        for r in runs
    ]
