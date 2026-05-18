from __future__ import annotations

from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.restaurant import Platform
from app.schemas.restaurant import PlatformOut

router = APIRouter(prefix="/offers", tags=["offers"])


@router.get("/platforms", response_model=List[PlatformOut])
def get_platforms(db: Session = Depends(get_db)):
    """Return all registered dining platforms with metadata."""
    platforms = db.execute(select(Platform).order_by(Platform.id)).scalars().all()
    return [PlatformOut.model_validate(p) for p in platforms]
