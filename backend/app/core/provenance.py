from __future__ import annotations

from datetime import datetime, timezone
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class DataSource(str, Enum):
    LIVE_API = "LIVE_API"
    CACHED_LIVE = "CACHED_LIVE"
    VERIFIED_STATIC = "VERIFIED_STATIC"
    DEMO_SNAPSHOT = "DEMO_SNAPSHOT"
    MODEL_ESTIMATE = "MODEL_ESTIMATE"
    USER_INPUT = "USER_INPUT"


class ResponseMeta(BaseModel):
    data_source: DataSource
    as_of: str = Field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    is_simulated: bool = False
    model_version: Optional[str] = None
    lang: str = "en"
    note: Optional[str] = None
    pagination: Optional[dict[str, Any]] = None


def envelope(
    data: Any,
    *,
    data_source: DataSource = DataSource.VERIFIED_STATIC,
    as_of: Optional[str] = None,
    is_simulated: bool = False,
    model_version: Optional[str] = None,
    lang: str = "en",
    note: Optional[str] = None,
    pagination: Optional[dict[str, Any]] = None,
) -> dict[str, Any]:
    meta = ResponseMeta(
        data_source=data_source,
        as_of=as_of or datetime.now(timezone.utc).isoformat(),
        is_simulated=is_simulated,
        model_version=model_version,
        lang=lang,
        note=note,
        pagination=pagination,
    )
    return {"data": data, "meta": meta.model_dump()}


def normalize_lang(lang: Optional[str]) -> str:
    if not lang:
        return "en"
    code = lang.strip().lower()[:2]
    return code if code in {"en", "hi", "gu"} else "en"


def pick_i18n(en: Optional[str], hi: Optional[str], gu: Optional[str], lang: str) -> str:
    if lang == "gu" and gu:
        return gu
    if lang == "hi" and hi:
        return hi
    return en or hi or gu or ""


def pick_json_i18n(payload: Optional[dict[str, Any]], lang: str, default: Any = None) -> Any:
    if not payload or not isinstance(payload, dict):
        return default
    if lang in payload and payload[lang] is not None:
        return payload[lang]
    return payload.get("en", default)

