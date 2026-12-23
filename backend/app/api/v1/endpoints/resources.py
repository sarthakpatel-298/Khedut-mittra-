from __future__ import annotations

import math
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.provenance import DataSource, envelope, normalize_lang, pick_i18n, pick_json_i18n
from app.db.models import District, Resource
from app.db.session import get_db

router = APIRouter(prefix="/resources", tags=["Farmer Resource Directory"])


@router.get("")
def list_resources(
    resource_type: Optional[str] = Query(None),
    district_id: Optional[int] = Query(None),
    search: Optional[str] = Query(None),
    page: int = Query(1, ge=1),
    page_size: int = Query(25, ge=1, le=100),
    lang: str = Query("en"),
    db: Session = Depends(get_db),
):
    lc = normalize_lang(lang)
    q = db.query(Resource)
    if resource_type:
        q = q.filter(Resource.resource_type == resource_type)
    if district_id:
        # Include state-wide schemes (district_id IS NULL) alongside district results
        q = q.filter((Resource.district_id == district_id) | (Resource.district_id.is_(None)))

    rows = q.order_by(Resource.is_verified.desc(), Resource.id.asc()).all()
    dist_map = {d.id: d for d in db.query(District).all()}

    items = []
    term = (search or "").strip().lower()
    for r in rows:
        name = pick_i18n(r.name_en, r.name_hi, r.name_gu, lc)
        desc = pick_json_i18n(r.description_i18n, lc, "")
        if term:
            hay = f"{r.name_en} {r.name_gu} {r.name_hi} {desc} {r.address or ''}".lower()
            if term not in hay:
                continue
        d_obj = dist_map.get(r.district_id) if r.district_id else None
        items.append(
            {
                "id": r.id,
                "resource_type": r.resource_type,
                "district_name": pick_i18n(d_obj.name_en, d_obj.name_hi, d_obj.name_gu, lc) if d_obj else None,
                "is_statewide": r.district_id is None,
                "name": name,
                "description": desc,
                "eligibility": pick_json_i18n(r.eligibility_i18n, lc, []),
                "documents": pick_json_i18n(r.documents_i18n, lc, []),
                "latitude": r.latitude,
                "longitude": r.longitude,
                "address": r.address,
                "phone": r.phone,
                "official_url": r.official_url,
                "is_verified": r.is_verified,
                "source_tag": r.source_tag,
                "last_verified_date": r.last_verified_date,
            }
        )

    total = len(items)
    total_pages = max(1, math.ceil(total / page_size))
    start = (page - 1) * page_size
    page_items = items[start : start + page_size]

    return envelope(
        page_items,
        data_source=DataSource.VERIFIED_STATIC,
        lang=lc,
        pagination={"page": page, "page_size": page_size, "total": total, "total_pages": total_pages},
    )

