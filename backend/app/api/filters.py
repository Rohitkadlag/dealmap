from __future__ import annotations

from typing import List, Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.restaurant import Restaurant
from app.schemas.restaurant import AreaFilter

router = APIRouter(prefix="/filters", tags=["filters"])


@router.get("/areas", response_model=List[AreaFilter])
def get_areas(
    lat: Optional[float] = Query(None, description="User latitude for radius filtering"),
    lng: Optional[float] = Query(None, description="User longitude for radius filtering"),
    radius_km: float = Query(15.0, ge=0.5, le=50.0),
    db: Session = Depends(get_db),
):
    """
    Return distinct localities with their restaurant counts.
    If lat/lng are provided, filter to restaurants within radius_km.
    """
    stmt = select(
        Restaurant.locality,
        func.count(Restaurant.id).label("count"),
    ).group_by(Restaurant.locality).order_by(func.count(Restaurant.id).desc())

    if lat is not None and lng is not None:
        radius_meters = radius_km * 1000
        stmt = stmt.where(
            func.ST_DWithin(
                Restaurant.location,
                func.ST_SetSRID(func.ST_MakePoint(lng, lat), 4326),
                radius_meters,
                True,
            )
        )

    rows = db.execute(stmt).all()

    return [
        AreaFilter(locality=row.locality, count=row.count)
        for row in rows
        if row.locality
    ]
