from __future__ import annotations

from typing import Any, Optional
from pydantic import BaseModel, Field

from app.core.provenance import DataSource


class ErrorDetail(BaseModel):
    field: str
    issue: str


class ErrorBody(BaseModel):
    code: str
    message: str
    details: Optional[list[ErrorDetail]] = None
    request_id: str


class ErrorResponse(BaseModel):
    error: ErrorBody


class MetaEnvelope(BaseModel):
    data_source: DataSource
    as_of: str
    is_simulated: bool = False
    model_version: Optional[str] = None
    lang: str = "en"
    note: Optional[str] = None
    pagination: Optional[dict[str, Any]] = None


class AreaInput(BaseModel):
    area_value: float = Field(gt=0, le=5000)
    area_unit: str = Field(
        default="bigha_saurashtra",
        pattern="^(bigha_saurashtra|bigha_standard|acre|hectare)$",
    )

