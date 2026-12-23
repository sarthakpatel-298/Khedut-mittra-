from __future__ import annotations

from typing import Optional

from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from app.core.provenance import DataSource, envelope, normalize_lang
from app.db.session import get_db
from app.services.assistant_service import answer_farmer_question

router = APIRouter(prefix="/assistant", tags=["KhedutMitra AI Farmer Assistant"])


class ChatReq(BaseModel):
    message: str = Field(min_length=1, max_length=800)
    lang: str = Field(default="en")
    district_id: Optional[int] = None
    last_crop_slug: Optional[str] = None


@router.post("/chat")
def chat_with_assistant(payload: ChatReq, db: Session = Depends(get_db)):
    lc = normalize_lang(payload.lang)
    result = answer_farmer_question(
        db,
        message=payload.message.strip(),
        lang=lc,
        district_id=payload.district_id,
        last_crop_slug=payload.last_crop_slug,
    )
    return envelope(
        result,
        data_source=DataSource.MODEL_ESTIMATE if result["mode"] == "gemini_grounded" else DataSource.VERIFIED_STATIC,
        lang=lc,
        note=(
            "Grounded in KhedutMitra database modules. No invented prices, no unsafe pesticide doses, "
            "and no guaranteed yields or profits."
        ),
    )

